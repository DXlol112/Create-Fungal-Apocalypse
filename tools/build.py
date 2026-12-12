"""Build the client release and the standalone server installer."""

import argparse
import json
import logging
import os
import shutil
import sys
import tomllib
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import upstream
from archive_pack import archive as write_archive
from archive_pack import write_setup
from client_options import write_options
from pack_build import (base_inventory, check_download_url, curse_replacements, digest, fetch, install_addition,
                        prepare_validation, read_json, required_mods, select_additions, write_json)
from publish_directory import publish
from registry_snapshot import read as read_registry

ROOT = Path(__file__).resolve().parents[1]
SERVER_SETUP_ZIP = "CFA-Server-Setup.zip"
CLIENT_CONFIGS = ("overrides/config/jei_plus_plus-client.toml", "overrides/config/supplementaries-client.toml",
                  "overrides/config/vd-client.toml", "overrides/config/cfa-darkness-client.toml",
                  "overrides/shaderpacks/Insanity-Shader-Universal-v1.650.zip.txt",
                  "overrides/shaderpacks/Hysteria-Shader-RemainsOfChaos-Edition-v1.0.0.zip.txt")
CLIENT_LICENSES = ("licenses/LGPL-3.0.txt", "licenses/MIT-TBMG.txt")
CLIENT_ASSETS = {
    ("config/paxi/datapacks", "alms_fungal_infection_ammo_crafting-1.20.1_1.0.0.zip"),
    ("mods", "pneumaticcraft-repressurized-6.0.20+mc1.20.1.jar"),
    ("tacz", "bgy_ag_v1.0.0.zip"),
}


def verify_manifest(manifest, lock, base_files, curse_files):
    removed_ids = {row["project_id"] for row in lock["removed"]}
    expected = {(pid, int(row["fileID"]), True) for pid, row in base_files.items()
                if pid not in removed_ids | curse_files.keys()}
    expected.update((pid, file["file_id"], True) for pid, (entry, file) in curse_files.items()
                    if entry["side"] != "server")
    actual = {(row["projectID"], row["fileID"], row["required"]) for row in manifest["files"]}
    loaders = [{"id": f"forge-{lock['forge']}", "primary": True}]
    if (actual != expected or len(actual) != len(manifest["files"]) or manifest["overrides"] != "overrides"
            or manifest["version"] != lock["version"] or manifest["minecraft"]["version"] != lock["minecraft"]
            or manifest["minecraft"]["modLoaders"] != loaders):
        raise ValueError("manifest.json расходится с закреплённым профилем")


def assemble_client(client, lock, assets, cache, progress_interval):
    overrides = client / "overrides"
    shared = (ROOT / "pack/server-setup-files.txt").read_text(encoding="utf-8").splitlines()
    for name in [*(name for name in shared if name.startswith("overrides/")), *CLIENT_CONFIGS]:
        source = (ROOT / name).resolve()
        target = (client / name).resolve()
        if not source.is_relative_to(ROOT / "overrides") or not target.is_relative_to(overrides.resolve()):
            raise ValueError(f"Недопустимый путь файла клиента: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    config = overrides / "config"
    branding = ROOT / "pack/branding"
    shutil.copyfile(branding / "icon.png", client / "icon.png")
    fancy_menu = config / "fancymenu"
    window_icons = fancy_menu / "assets/icons"
    window_icons.mkdir(parents=True)
    shutil.copyfile(ROOT / "pack/fancymenu-options.txt", fancy_menu / "options.txt")
    for name in ("icon-16.png", "icon-32.png", "icon.icns"):
        shutil.copyfile(branding / name, window_icons / name)

    (config / "bcc-common.toml").write_text(
        '[general]\n'
        'modpackProjectID = 1207025\n'
        'modpackName = "Create: Fungal Apocalypse"\n'
        f'modpackVersion = {json.dumps(lock["version"])}\n'
        'useMetadata = false\n', encoding="utf-8")
    (config / "xenon++.toml").write_text(
        '[xenonextras.general]\n'
        'fpsDisplay = "OFF"\n\n'
        '[xenonextras.quality.darkness]\n'
        'mode = "OFF"\n', encoding="utf-8")
    (config / "oculus.properties").write_text("enableShaders=false\n", encoding="utf-8")
    write_json(config / "immediatelyfast.json", {"hud_batching": False})
    (config / "sodiumdynamiclights-client.toml").write_text(
        '[sodiumdynamiclights]\nmode = "FAST"\n', encoding="utf-8")
    shutil.copyfile(ROOT / "pack/client-spore.toml", config / "sporeconfig.toml")
    upstream.patch_client_moon_phases(overrides, ROOT / "pack/client-moon-phases.toml")
    write_options(overrides / "options.txt", read_json(ROOT / "pack/client-options.json"))

    for entry in assets:
        source = fetch(entry, cache, progress_interval=progress_interval)
        logging.info("SHA-256 совпадает: %s", source.name)
        if "pneumaticcraft" in entry.get("mod_ids", []):
            upstream.fix_pneumaticcraft_guide(source, overrides)
        else:
            install_addition(ROOT, entry, source, overrides)
    return overrides


def write_archives(output, client, version, settings):
    shutil.copyfile(ROOT / "LICENSE", client / "LICENSE")
    shutil.copyfile(ROOT / "pack/client-credits.md", client / "THIRD_PARTY_NOTICES.md")
    (client / "licenses").mkdir()
    for name in CLIENT_LICENSES:
        shutil.copyfile(ROOT / "pack" / name, client / name)
    source = client / "cfa-source"
    shutil.copytree(ROOT / "tools/forge", source / "tools/forge")
    shutil.copyfile(ROOT / "LICENSE", source / "LICENSE")
    shutil.copyfile(ROOT / "tools/build_guard.py", source / "tools/build_guard.py")
    (source / "pack").mkdir()
    shutil.copyfile(ROOT / "pack/bunker-placement.json", source / "pack/bunker-placement.json")
    combat_template = Path("overrides/defaultconfigs/cfa-spore-combat.toml")
    (source / combat_template.parent).mkdir(parents=True)
    shutil.copyfile(ROOT / combat_template, source / combat_template)
    client_zip = output / f"Create Fungal Apocalypse {version}.zip"
    required = {"manifest.json", "icon.png", "overrides/options.txt", "overrides/config/fancymenu/options.txt",
                "overrides/config/supplementaries-client.toml", "THIRD_PARTY_NOTICES.md", "LICENSE", *CLIENT_LICENSES}
    client_checksum = write_archive(client, client_zip, required, settings)

    setup_zip = output / SERVER_SETUP_ZIP
    write_setup(ROOT, setup_zip)
    setup_checksum = digest(setup_zip)
    logging.info("%s: CRC OK, SHA-256 %s", setup_zip.name, setup_checksum)
    (output / "SHA256SUMS").write_text(
        f"{client_checksum}  {client_zip.name}\n{setup_checksum}  {setup_zip.name}\n",
        encoding="ascii",
    )


def build(lock, manifest, output, cache, settings):
    selected = select_additions(lock)
    curse_files = curse_replacements(selected)
    base_files = base_inventory(ROOT)
    verify_manifest(manifest, lock, base_files, curse_files)
    inventory = required_mods(ROOT, lock, base_files, selected, curse_files)

    downloads = [curse_files[pid] if pid in curse_files else (base_files[pid], base_files[pid])
                 for pid in (row["projectID"] for row in manifest["files"])]
    manifest_mods = {entry["filename"] for entry, _ in downloads if entry["filename"].endswith(".jar")}
    client_datapacks = [entry for entry in selected if entry["target"] == "mods"
                        and entry["mod_ids"] == ["tbmg"] and entry["side"] != "server"
                        and entry["filename"] not in manifest_mods]
    if client_datapacks:
        tbmg, = client_datapacks
        check_download_url(tbmg["url"])
        inventory["client_tbmg"] = {key: tbmg[key] for key in ("url", "sha256")}

    assets = [entry for entry in selected if (entry["target"], entry["filename"]) in CLIENT_ASSETS]
    if {(entry["target"], entry["filename"]) for entry in assets} != CLIENT_ASSETS:
        raise ValueError("В закреплённом профиле отсутствует файл, указанный в условиях релиза")

    logging_settings = settings["logging"]
    progress_interval = logging_settings["progress_refresh_seconds" if sys.stdout.isatty()
                                         else "non_interactive_log_interval_seconds"]
    client = output / "client"
    overrides = assemble_client(client, lock, assets, cache, progress_interval)
    write_json(client / "manifest.json", manifest)

    embedded = {row["filename"]: row["sha256"] for row in read_json(ROOT / "pack/local-mods.json")}
    packaged = {item.name: digest(item) for item in (overrides / "mods").iterdir()}
    if packaged != embedded:
        raise ValueError("Встроенные JAR не совпадают с перечнем и SHA-256 релизного профиля")

    expected_client = {row["filename"] for row in inventory["mods"] if "client" in row["sides"]}
    download_mods = manifest_mods | {entry["filename"] for entry in client_datapacks}
    if download_mods & embedded.keys() or (download_mods | embedded.keys()) != expected_client:
        raise ValueError("Состав клиентского экспорта расходится с обязательными модами")

    registry = read_registry(ROOT / "pack/quest-registry.json.gz")
    prepare_validation(ROOT, overrides, inventory, registry, cfa_texts_only=True)
    filenames = sorted([*embedded, *(file.get("filename", entry["filename"]) for entry, file in downloads),
                        *(entry["filename"] for entry in client_datapacks)],
                       key=str.casefold)
    (output / "client-files.txt").write_text("\n".join(filenames) + "\n", encoding="utf-8")
    write_archives(output, client, lock["version"], settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", help="ожидаемая версия из manifest.json и pack/files.lock.json")
    parser.add_argument("--output", type=Path,
                        help="новый каталог вывода (dist/<версия> или dist/server-setup по умолчанию)")
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--server-setup", action="store_true", help=f"собрать только {SERVER_SETUP_ZIP}")
    args = parser.parse_args()
    lock = read_json(ROOT / "pack/files.lock.json")
    manifest = read_json(ROOT / "manifest.json")
    version = lock["version"]
    if manifest["version"] != version:
        parser.error(f"версия manifest.json ({manifest['version']}) расходится с pack/files.lock.json ({version})")
    if args.version is not None and args.version != version:
        parser.error(f"запрошена версия {args.version}, в профиле закреплена {version}")
    default_output = ROOT / "dist" / ("server-setup" if args.server_setup else version)
    output = (args.output or default_output).absolute()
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
        build(lock, manifest, result, cache, settings)
        publish(result, output)
    print(output)


if __name__ == "__main__":
    main()
