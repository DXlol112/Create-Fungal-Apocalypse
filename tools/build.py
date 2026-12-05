"""Assemble a local client export and dedicated server from pinned files."""

import argparse
import json
import logging
import os
import shutil
import sys
import tomllib
import zipfile
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import upstream
from archive_pack import archive as write_archive
from archive_pack import write_setup
from pack_build import (apply_overrides, assemble_server, base_inventory, checked_registry, curse_replacements,
                        digest, fetch, install_addition, prepare_validation, read_json, required_mods,
                        select_additions, unpack, write_json)
from publish_directory import publish
from validate_mods import validate

ROOT = Path(__file__).resolve().parents[1]
SERVER_SETUP_ZIP = "CFA-Server-Setup.zip"


def client_manifest(source, lock, curse_files):
    with zipfile.ZipFile(source) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    removed_ids = {row["project_id"] for row in lock["removed"]}
    reused = [row for row in manifest["files"] if row["projectID"] not in removed_ids | curse_files.keys()]
    reused.extend({"projectID": pid, "fileID": file["file_id"], "required": True}
                  for pid, (entry, file) in curse_files.items() if entry["side"] != "server")
    manifest.update(name="Create: Fungal Apocalypse", author="DXlol112", version=lock["version"], files=reused)
    manifest["minecraft"]["modLoaders"][0]["id"] = f"forge-{lock['forge']}"
    return manifest


def assemble_client(source, client, lock, selected, files, curse_client_filenames, medical_report):
    client.mkdir(parents=True)
    logging.info("Распаковка и очистка исходных настроек")
    unpack(source, client, {"overrides"}, {row["filename"] for row in lock["removed"]})
    overrides = client / "overrides"
    apply_overrides(ROOT, overrides, lock["version"])
    xenon_config = overrides / "config/xenon++.toml"
    xenon_config.write_bytes(upstream.without_xenon_darkness(xenon_config.read_bytes()))
    upstream.patch_client_moon_phases(overrides, ROOT / "pack/client-moon-phases.toml")
    branding = ROOT / "pack" / "branding"
    menu = overrides / "config" / "fancymenu"
    window_icons = menu / "assets" / "icons"
    window_icons.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "pack/fancymenu-options.txt", menu / "options.txt")
    shutil.copyfile(branding / "icon.png", overrides / "icon.png")
    for name in ("icon-16.png", "icon-32.png", "icon.icns"):
        shutil.copyfile(branding / name, window_icons / name)
    shutil.copyfile(overrides / "config/yosby/options.txt", overrides / "options.txt")

    for entry in selected:
        if "pneumaticcraft" in entry.get("mod_ids", []):
            upstream.fix_pneumaticcraft_guide(files[entry["filename"]], overrides)
        if entry["side"] != "server" and entry["filename"] not in curse_client_filenames:
            install_addition(ROOT, entry, files[entry["filename"]], overrides, medical_report)
    return overrides


def verify_manifest(manifest, committed):
    if ({(x["projectID"], x["fileID"], x["required"]) for x in committed["files"]} !=
            {(x["projectID"], x["fileID"], x["required"]) for x in manifest["files"]} or
            committed["version"] != manifest["version"] or committed["minecraft"] != manifest["minecraft"]):
        raise ValueError("manifest.json расходится с закреплённым профилем")


def verify_mods(server, inventory, client_files):
    logging.info("Проверка модов выделенного сервера")
    errors = validate(server, "server", inventory)
    if errors:
        raise ValueError("\n".join(errors))
    expected_client = {row["filename"] for row in inventory["mods"] if "client" in row["sides"]}
    if expected_client != {n for n in client_files if n.endswith(".jar")}:
        raise ValueError("Состав клиентского экспорта расходится с обязательными модами")


def write_archives(output, client, version, settings):
    shutil.copyfile(ROOT / "LICENSE", client / "LICENSE")
    source = client / "cfa-source"
    shutil.copytree(ROOT / "tools/forge", source / "tools/forge")
    shutil.copyfile(ROOT / "LICENSE", source / "LICENSE")
    shutil.copyfile(ROOT / "tools/build_guard.py", source / "tools/build_guard.py")
    (source / "pack").mkdir()
    shutil.copyfile(ROOT / "pack/bunker-placement.json", source / "pack/bunker-placement.json")
    client_zip = output / f"Create Fungal Apocalypse {version}.zip"
    client_checksum = write_archive(client, client_zip, {"manifest.json", "overrides/options.txt",
                                                        "overrides/icon.png", "LICENSE"}, settings)

    setup_zip = output / SERVER_SETUP_ZIP
    write_setup(ROOT, setup_zip)
    setup_checksum = digest(setup_zip)
    logging.info("%s: CRC OK, SHA-256 %s", setup_zip.name, setup_checksum)
    (output / "SHA256SUMS").write_text(
        f"{client_checksum}  {client_zip.name}\n{setup_checksum}  {setup_zip.name}\n",
        encoding="ascii",
    )


def build(lock, output, cache, settings):
    base = lock["base"]
    selected = select_additions(lock)
    curse_files = curse_replacements(selected)
    curse_client_filenames = {entry["filename"]: file.get("filename", entry["filename"])
                             for entry, file in curse_files.values() if entry["side"] != "server"}

    total = 2 + len(selected)
    logging_settings = settings["logging"]
    progress_interval = logging_settings["progress_refresh_seconds" if sys.stdout.isatty()
                                         else "non_interactive_log_interval_seconds"]

    def fetch_input(entry, index):
        file = fetch(entry, cache, progress_interval=progress_interval)
        logging.info("SHA-256 совпадает [%d/%d]: %s", index, total, file.name)
        return file

    logging.info("Проверка SHA-256 исходных пакетов и файлов профиля (всего файлов — %d)", total)
    client_zip = fetch_input(base["client"], 1)
    server_zip = fetch_input(base["server"], 2)
    manifest = client_manifest(client_zip, lock, curse_files)
    verify_manifest(manifest, read_json(ROOT / "manifest.json"))
    files = {entry["filename"]: fetch_input(entry, index) for index, entry in enumerate(selected, 3)}
    files[base["server"]["filename"]] = server_zip
    logging.info("Проверка SHA-256 завершена")

    output.mkdir(parents=True, exist_ok=True)
    client = output / "client"
    server = output / "server"
    medical_report = {}
    assemble_server(ROOT, lock, server, files, selected, medical_report)
    overrides = assemble_client(client_zip, client, lock, selected, files,
                                curse_client_filenames, medical_report)
    write_json(client / "manifest.json", manifest)
    write_json(output / "medical-changes.json", medical_report)

    base_files = base_inventory(ROOT)
    client_files = [curse_files[row["projectID"]][0]["filename"] if row["projectID"] in curse_files
                    else base_files[row["projectID"]]["filename"] for row in manifest["files"]]
    client_files.extend(item.name for item in (overrides / "mods").glob("*.jar"))
    inventory = required_mods(ROOT, lock, base_files, selected, curse_files)
    verify_mods(server, inventory, client_files)
    registry = checked_registry(ROOT, server)
    for target in (overrides, server):
        prepare_validation(ROOT, target, inventory, registry)

    client_download_names = [curse_client_filenames.get(name, name) for name in client_files]
    server_files = [item.name for item in (server / "mods").glob("*.jar")]
    for role, filenames in (("client", client_download_names), ("server", server_files)):
        (output / f"{role}-files.txt").write_text("\n".join(sorted(filenames, key=str.casefold)) + "\n", encoding="utf-8")
    write_archives(output, client, manifest["version"], settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "alpha")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--server-setup", action="store_true", help=f"собрать только {SERVER_SETUP_ZIP}")
    args = parser.parse_args()
    output = args.output.absolute()
    output = output.parent.resolve() / output.name
    if os.path.lexists(output):
        parser.error("укажите новый каталог вывода")
    if args.server_setup:
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="cfa-", dir=output.parent) as temp:
            result = Path(temp) / "setup"
            result.mkdir()
            write_setup(ROOT, result / SERVER_SETUP_ZIP)
            publish(result, output)
        print(output / SERVER_SETUP_ZIP)
        return

    cache = args.cache.resolve()
    if output == cache or output in cache.parents:
        parser.error("укажите новый каталог вывода, отдельный от кеша")
    cache.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with (ROOT / "pack/build-settings.toml").open("rb") as stream:
        settings = tomllib.load(stream)
    logs = ROOT / settings["logging"]["log_directory"]
    logs.mkdir(parents=True, exist_ok=True)
    logfile = logs / f"{datetime.now():%Y%m%d-%H%M%S-%f}.log"
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(logfile, encoding="utf-8"), logging.StreamHandler(sys.stdout)])
    with TemporaryDirectory(prefix="cfa-", dir=output.parent) as temp:
        result = Path(temp) / "build"
        build(read_json(ROOT / "pack" / "files.lock.json"), result, cache, settings)
        publish(result, output)
    print(output)


if __name__ == "__main__":
    main()
