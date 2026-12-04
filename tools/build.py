"""Assemble a local client export and dedicated server from pinned files."""

import argparse
import json
import logging
import shutil
import sys
import tomllib
import zipfile
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import upstream
from archive_pack import archive as write_archive
from pack_build import (apply_overrides, assemble_server, base_inventory, checked_registry, curse_replacements,
                        fetch, install_addition, prepare_validation, read_json, required_mods, select_additions,
                        unpack, write_json)
from setup_archive import write_setup
from publish_directory import publish
from validate_mods import validate

ROOT = Path(__file__).resolve().parents[1]


def build(lock, output, cache, settings):
    base = lock["base"]
    selected = select_additions(lock)

    logging.info("Проверка SHA-256 исходных пакетов и файлов профиля")
    client_zip = fetch(base["client"], cache)
    server_zip = fetch(base["server"], cache)
    with zipfile.ZipFile(client_zip) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    removed_ids = {row["project_id"] for row in lock["removed"]}
    removed_names = {row["filename"] for row in lock["removed"]}
    curse_files = curse_replacements(selected)
    curse_client_filenames = {entry["filename"]: file.get("filename", entry["filename"])
                             for entry, file in curse_files.values() if entry["side"] != "server"}
    reused = [row for row in manifest["files"] if row["projectID"] not in removed_ids | curse_files.keys()]
    reused.extend({"projectID": pid, "fileID": file["file_id"], "required": True}
                  for pid, (entry, file) in curse_files.items() if entry["side"] != "server")
    manifest.update(name="Create: Fungal Apocalypse", author="DXlol112", version=lock["version"], files=reused)
    manifest["minecraft"]["modLoaders"][0]["id"] = f"forge-{lock['forge']}"

    client = output / "client"
    server = output / "server"
    client.mkdir(parents=True)
    logging.info("Распаковка и очистка исходных настроек")
    unpack(client_zip, client, {"overrides"}, removed_names)
    overrides = client / "overrides"
    apply_overrides(ROOT, overrides)
    branding = ROOT / "pack" / "branding"
    menu = overrides / "config" / "fancymenu"
    window_icons = menu / "assets" / "icons"
    window_icons.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "pack/fancymenu-options.txt", menu / "options.txt")
    shutil.copyfile(branding / "icon.png", overrides / "icon.png")
    for name in ("icon-16.png", "icon-32.png", "icon.icns"):
        shutil.copyfile(branding / name, window_icons / name)
    shutil.copyfile(overrides / "config/yosby/options.txt", overrides / "options.txt")

    files = {entry["filename"]: fetch(entry, cache) for entry in selected}
    files[base["server"]["filename"]] = server_zip
    medical_report = {}
    assemble_server(ROOT, lock, server, files, selected, medical_report)
    for entry in selected:
        if "pneumaticcraft" in entry.get("mod_ids", []):
            upstream.fix_pneumaticcraft_guide(files[entry["filename"]], overrides)
        if entry["side"] != "server" and entry["filename"] not in curse_client_filenames:
            install_addition(ROOT, entry, files[entry["filename"]], overrides, medical_report)

    write_json(client / "manifest.json", manifest)
    write_json(output / "medical-changes.json", medical_report)
    base_files = base_inventory(ROOT)
    client_files = [curse_files[row["projectID"]][0]["filename"] if row["projectID"] in curse_files
                    else base_files[row["projectID"]]["filename"] for row in manifest["files"]]
    client_files.extend(item.name for item in (overrides / "mods").glob("*.jar"))
    client_download_names = [curse_client_filenames.get(name, name) for name in client_files]
    server_files = [item.name for item in (server / "mods").glob("*.jar")]
    for role, filenames in (("client", client_download_names), ("server", server_files)):
        (output / f"{role}-files.txt").write_text("\n".join(sorted(filenames, key=str.casefold)) + "\n", encoding="utf-8")
    inventory = required_mods(ROOT, lock, base_files, selected, curse_files)
    committed = read_json(ROOT / "manifest.json")
    if ({(x["projectID"], x["fileID"], x["required"]) for x in committed["files"]} !=
            {(x["projectID"], x["fileID"], x["required"]) for x in manifest["files"]} or
            committed["version"] != manifest["version"] or committed["minecraft"] != manifest["minecraft"]):
        raise ValueError("manifest.json расходится с закреплённым профилем")
    registry = checked_registry(ROOT, server)
    for target in (overrides, server):
        prepare_validation(ROOT, target, inventory, registry)
    logging.info("Проверка модов выделенного сервера")
    errors = validate(server, "server", inventory)
    if errors:
        raise ValueError("\n".join(errors))
    expected_client = {row["filename"] for row in inventory["mods"] if "client" in row["sides"]}
    if expected_client != {n for n in client_files if n.endswith(".jar")}:
        raise ValueError("Состав клиентского экспорта расходится с обязательными модами")
    checksums = []
    for instance, path, required in (("client", client, {"manifest.json", "overrides/options.txt",
                                                        "overrides/icon.png"}),
                                     ("server", server, {"manage.sh", "start.sh", "backup.sh"})):
        dest = output / f"Create-Fungal-Apocalypse-{instance}.zip"
        checksums.append(f"{write_archive(path, dest, required, settings)}  {dest.name}")
    (output / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "alpha")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--server-setup", action="store_true", help="собрать только CFA-Server-Setup.zip")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.server_setup:
        if output.exists():
            parser.error("укажите новый каталог вывода")
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix="cfa-", dir=output.parent) as temp:
            result = Path(temp) / "setup"
            result.mkdir()
            write_setup(ROOT, result / "CFA-Server-Setup.zip")
            publish(result, output)
        print(output / "CFA-Server-Setup.zip")
        return

    cache = args.cache.resolve()
    if output.exists() or output == cache or output in cache.parents:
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
