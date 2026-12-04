"""Assemble a local client export and dedicated server from pinned files."""

import argparse
import csv
import hashlib
import json
import logging
import shutil
import sys
import time
import tomllib
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

import registry_snapshot
import upstream
from archive_pack import archive as write_archive
from check_localization import check as check_localization
from publish_directory import publish
from validate_mods import validate
from validate_quests import check as check_quests

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(entry, cache):
    file = cache / entry["filename"]
    if not file.is_file() or digest(file) != entry["sha256"]:
        partial = file.with_name(file.name + ".download")
        request = urllib.request.Request(entry["url"], headers={"User-Agent": "Create-Fungal-Apocalypse"})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as stream:
            shutil.copyfileobj(response, stream)
        if digest(partial) != entry["sha256"]:
            partial.unlink()
            raise ValueError(f"SHA-256 не совпадает для {file.name}")
        partial.replace(file)
    return file


def unpack(file, target, roots, excluded):
    with zipfile.ZipFile(file) as archive:
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if (member.is_dir() or path.parts[0] not in roots or path.name in excluded
                    or path.name.endswith(".disabled") or upstream.excluded(path.as_posix())):
                continue
            if path.is_absolute() or ".." in path.parts or "\\" in member.filename or ":" in member.filename:
                raise ValueError(f"Недопустимый путь в архиве {file.name}")
            output = target.joinpath(*path.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, output.open("wb") as destination:
                shutil.copyfileobj(source, destination)


def pack_medical(source, target, report):
    changes = read_json(ROOT / "pack" / "bgyag-balance.json")
    edits = {}
    with zipfile.ZipFile(source) as original:
        for name, change in changes.items():
            recipe_path = f"data/bgy_ag/recipes/consumable/{name}.json"
            index_path = f"data/bgy_ag/index/consumable/{name}.json"
            recipe = json.loads(original.read(recipe_path))
            index = json.loads(original.read(index_path))
            before_recipe = json.loads(original.read(recipe_path))
            before_stats = json.loads(original.read(index_path))["data"]
            if "ingredients" in change:
                previous = {v["item"]["item"]: v["count"] for v in recipe["materials"] if "item" in v["item"]}
                for ingredient, count in change["ingredients"].items():
                    extra = count - previous.get(ingredient, 0)
                    if extra <= 0:
                        continue
                    for material in recipe["materials"]:
                        if material["item"].get("item") == ingredient:
                            material["count"] += extra
                            break
                    else:
                        recipe["materials"].append({"item": {"item": ingredient}, "count": count})
            if "output" in change:
                recipe["result"]["item"]["count"] = change["output"]
            index["data"].update(change.get("stats", {}))
            report[name] = {"before": {"recipe": before_recipe, "stats": before_stats},
                            "after": {"recipe": recipe, "stats": index["data"]}}
            edits[recipe_path] = recipe
            edits[index_path] = index

        for path in original.namelist():
            if not path.startswith("data/bgy_ag/index/consumable/") or not path.endswith(".json"):
                continue
            name = PurePosixPath(path).stem
            if name in report:
                continue
            unchanged = {
                "recipe": json.loads(original.read(f"data/bgy_ag/recipes/consumable/{name}.json")),
                "stats": json.loads(original.read(path))["data"],
            }
            report[name] = {"before": unchanged, "after": unchanged}

        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as result:
            for entry in original.infolist():
                if entry.filename in edits:
                    data = json.dumps(edits[entry.filename], ensure_ascii=False, indent=2).encode("utf-8")
                else:
                    data = original.read(entry)
                result.writestr(entry, data)
            result.writestr(zipfile.ZipInfo("CFA-CREDITS.txt"), "Based on bgy_ag by 碧根果Ag\nhttps://space.bilibili.com/3546390680570138\n")


def build(lock, output, cache, settings):
    base = lock["base"]
    selected = [entry for entry in lock["additions"] if entry["enabled"]]
    if any(entry["virus_check_required"] and entry.get("virustotal", {}).get("result") != "no-detections"
           for entry in selected):
        raise ValueError("В профиле есть файл, для которого ещё нет результата VirusTotal")

    logging.info("Проверка SHA-256 исходных пакетов и файлов профиля")
    client_zip = fetch(base["client"], cache)
    server_zip = fetch(base["server"], cache)
    with zipfile.ZipFile(client_zip) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    removed_ids = {row["project_id"] for row in lock["removed"]}
    removed_names = {row["filename"] for row in lock["removed"]}
    curse_files = {}
    for entry in selected:
        if entry["target"] != "mods":
            continue
        file = entry.get("client_curseforge")
        if file is None and entry["platform"] == "curseforge":
            file = entry
        if file is not None:
            curse_files[file["project_id"]] = (entry, file)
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
    server.mkdir()
    logging.info("Распаковка и очистка исходных настроек")
    unpack(client_zip, client, {"overrides"}, removed_names)
    unpack(server_zip, server, {"config", "defaultconfigs", "mods", "schematics"}, removed_names)
    overrides = client / "overrides"
    for target in (overrides, server):
        upstream.clean(target)
        shutil.copytree(ROOT / "overrides", target, dirs_exist_ok=True)
    branding = ROOT / "pack" / "branding"
    menu = overrides / "config" / "fancymenu"
    window_icons = menu / "assets" / "icons"
    window_icons.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "pack/fancymenu-options.txt", menu / "options.txt")
    shutil.copyfile(branding / "icon.png", overrides / "icon.png")
    for name in ("icon-16.png", "icon-32.png", "icon.icns"):
        shutil.copyfile(branding / name, window_icons / name)
    shutil.copyfile(overrides / "config/yosby/options.txt", overrides / "options.txt")

    def install(entry, base_path):
        path = base_path / entry["target"] / entry["filename"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if entry["filename"] == "bgy_ag_v1.0.0.zip":
            pack_medical(files[entry["filename"]], path, medical_report)
        else:
            shutil.copyfile(files[entry["filename"]], path)

    files = {entry["filename"]: fetch(entry, cache) for entry in selected}
    medical_report = {}
    for entry in selected:
        logging.info("Установка %s (%s)", entry["filename"], entry["side"])
        if "pneumaticcraft" in entry.get("mod_ids", []):
            upstream.fix_pneumaticcraft_guide(files[entry["filename"]], overrides)
        if entry["side"] != "client":
            install(entry, server)
        if entry["side"] != "server" and entry["filename"] not in curse_client_filenames:
            install(entry, overrides)

    for item in (ROOT / "server").iterdir():
        if item.is_file() and not item.name.startswith("."):
            (server / item.name).write_text(item.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    (server / "forge-version.txt").write_text(f"{lock['forge']}\n", encoding="ascii", newline="\n")
    write_json(client / "manifest.json", manifest)
    write_json(output / "medical-changes.json", medical_report)
    with (ROOT / "pack" / "base-mods.tsv").open(encoding="utf-8", newline="") as index:
        base_files = {int(row["projectID"]): row for row in csv.DictReader(index, delimiter="\t")}
    client_files = [curse_files[row["projectID"]][0]["filename"] if row["projectID"] in curse_files
                    else base_files[row["projectID"]]["filename"] for row in manifest["files"]]
    client_files.extend(item.name for item in (overrides / "mods").glob("*.jar"))
    client_download_names = [curse_client_filenames.get(name, name) for name in client_files]
    server_files = [item.name for item in (server / "mods").glob("*.jar")]
    for role, filenames in (("client", client_download_names), ("server", server_files)):
        (output / f"{role}-files.txt").write_text("\n".join(sorted(filenames, key=str.casefold)) + "\n", encoding="utf-8")
    expected = read_json(ROOT / "pack/local-mods.json")
    base_metadata = read_json(ROOT / "pack/base-mod-metadata.json")
    for pid, row in base_files.items():
        if pid in removed_ids | curse_files.keys() or not row["filename"].endswith(".jar"):
            continue
        sides = ["client"]
        if row["present_on_server"] == "yes":
            sides.append("server")
        expected.append(dict(**base_metadata[row["sha256"]], filename=row["filename"], sha256=row["sha256"], source=row["source"],
                             name=row["project"], sides=sides, dependencies=row["required_jar_dependencies"]))
    for row in selected:
        if row["target"] == "mods":
            sides = ["client", "server"] if row["side"] == "both" else [row["side"]]
            expected.append({**{k: row[k] for k in ("filename", "sha256", "source", "mod_ids",
                                                    "version", "dependencies")}, "sides": sides})
    inventory = dict(mods=expected, excluded_hashes=[row["sha256"] for pid, row in base_files.items()
                                                     if pid in removed_ids])
    committed = read_json(ROOT / "manifest.json")
    if ({(x["projectID"], x["fileID"], x["required"]) for x in committed["files"]} !=
            {(x["projectID"], x["fileID"], x["required"]) for x in manifest["files"]} or
            committed["version"] != manifest["version"] or committed["minecraft"] != manifest["minecraft"]):
        raise ValueError("manifest.json расходится с закреплённым профилем")
    snapshot = ROOT / "pack/quest-registry.json.gz"
    registry = registry_snapshot.read(snapshot)
    if registry["fingerprint"] != registry_snapshot.fingerprint(server):
        raise ValueError("Изменились моды или рецепты. Обновите экспорт из запущенного тестового Forge.")
    for target in (overrides, server):
        folder = target / "config/cfa"
        folder.mkdir(parents=True, exist_ok=True)
        write_json(folder / "required-mods.json", inventory)
        shutil.copyfile(snapshot, folder / snapshot.name)
        shutil.copyfile(ROOT / "pack/quest-id-migration.json", folder / "quest-id-migration.json")
        (target / "tools").mkdir(exist_ok=True)
        for name in ("validate_mods.py", "validate_quests.py", "check_localization.py", "quest_snbt.py",
                     "update_instance.py", "registry_snapshot.py", "publish_directory.py"):
            shutil.copyfile(ROOT / "tools" / name, target / "tools" / name)
        report = check_quests(target, registry)
        report["localization_keys"] = check_localization(target)
        write_json(target / "config/cfa/quest-validation.json", report)
    logging.info("Проверка модов выделенного сервера")
    errors = validate(server, "server", inventory)
    if errors:
        raise ValueError("\n".join(errors))
    expected_client = {row["filename"] for row in expected if "client" in row["sides"]}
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
    args = parser.parse_args()
    output = args.output.resolve()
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
