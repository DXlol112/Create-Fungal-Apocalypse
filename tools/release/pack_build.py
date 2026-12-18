"""Assemble pinned CFA files for the local build and server installer."""

import csv
import hashlib
import json
import logging
import os
import shutil
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from tests.validation.check_localization import check as check_localization
from tests.validation.validate_quests import check as check_quests
from tools.instance.server_world import configure_servercore
from tools.release import upstream
from tools.validation import registry_snapshot


RUNTIME_PYTHON_FILES = (
    "tests/__init__.py",
    "tests/validation/__init__.py",
    "tests/validation/check_localization.py",
    "tests/validation/validate_mods.py",
    "tests/validation/validate_quests.py",
    "tools/__init__.py",
    "tools/instance/__init__.py",
    "tools/instance/client_options.py",
    "tools/instance/publish_directory.py",
    "tools/instance/server_world.py",
    "tools/instance/update_instance.py",
    "tools/validation/__init__.py",
    "tools/validation/quest_snbt.py",
    "tools/validation/registry_snapshot.py",
)
SERVER_FILES = (
    "backup.py", "backup.toml", "cfa-console.xml", "pregen.py", "server.properties", "user_jvm_args.txt",
    "standard-java17.txt",
    *(("manage.bat", "manage.py", "start.py") if os.name == "nt" else ("manage.sh", "start.sh")),
)
DOWNLOAD_HOSTS = {
    "mediafilez.forgecdn.net", "cdn.modrinth.com", "maven.minecraftforge.net",
    "libraries.minecraft.net", "piston-data.mojang.com",
}


def check_download_url(url):
    url = urllib.parse.urlsplit(url)
    if url.scheme != "https" or url.hostname not in DOWNLOAD_HOSTS or url.port not in (443, None):
        raise ValueError(f"Недопустимый источник загрузки: {url.geturl()}")


class OfficialRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_download_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _progress_chunks(stream, action, name, interval):
    logging.info("%s: %s", action, name)
    size = 0
    last = time.monotonic()
    while chunk := stream.read1(1024 * 1024):
        yield chunk
        size += len(chunk)
        now = time.monotonic()
        if now - last >= interval:
            logging.info("%s: %s (%.1f МиБ)", action, name, size / 2**20)
            last = now


def digest(path, *, progress_interval=None, name=None):
    with path.open("rb") as stream:
        if progress_interval is None:
            return hashlib.file_digest(stream, "sha256").hexdigest()
        checksum = hashlib.sha256()
        for chunk in _progress_chunks(stream, "Проверка SHA-256", name or path.name, progress_interval):
            checksum.update(chunk)
        return checksum.hexdigest()


def fetch(entry, cache, downloads=None, *, progress_interval=None):
    file = cache / entry["filename"]
    manual = downloads / file.name if downloads is not None else None
    if manual is not None and not manual.is_file():
        manual = None
    if manual is None and file.is_file():
        if digest(file, progress_interval=progress_interval) == entry["sha256"]:
            return file
        if progress_interval is not None:
            logging.warning("SHA-256 файла в кеше не совпадает, файл будет загружен заново: %s", file.name)
    stream = NamedTemporaryFile(dir=cache, prefix=".cfa-download-", delete=False)
    partial = Path(stream.name)
    try:
        with stream:
            if manual is not None:
                with manual.open("rb") as source:
                    shutil.copyfileobj(source, stream)
            else:
                check_download_url(entry["url"])
                request = urllib.request.Request(entry["url"], headers={"User-Agent": "Create-Fungal-Apocalypse"})
                opener = urllib.request.build_opener(OfficialRedirects())
                if progress_interval is not None:
                    logging.info("Подключение для загрузки: %s", file.name)
                with opener.open(request, timeout=30) as response:
                    if progress_interval is None:
                        shutil.copyfileobj(response, stream)
                    else:
                        for chunk in _progress_chunks(response, "Загрузка", file.name, progress_interval):
                            stream.write(chunk)
        if digest(partial, progress_interval=progress_interval, name=file.name) != entry["sha256"]:
            src = manual or entry["url"]
            raise ValueError(f"SHA-256 не совпадает: {src}")
        partial.replace(file)
    finally:
        partial.unlink(missing_ok=True)
    return file


def unpack(file, target, roots, excluded):
    with zipfile.ZipFile(file) as archive:
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if (member.is_dir() or not path.parts or path.parts[0] not in roots or path.name in excluded
                    or path.name.endswith(".disabled") or upstream.excluded(path.as_posix())):
                continue
            if path.is_absolute() or ".." in path.parts or "\\" in member.filename or ":" in member.filename:
                raise ValueError(f"Недопустимый путь в архиве {file.name}")
            output = target.joinpath(*path.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, output.open("wb") as destination:
                shutil.copyfileobj(source, destination)


def pack_medical(source, target, root):
    changes = read_json(root / "pack" / "bgyag-balance.json")
    edits = {}
    with zipfile.ZipFile(source) as original:
        for name, change in changes.items():
            recipe_path = f"data/bgy_ag/recipes/consumable/{name}.json"
            index_path = f"data/bgy_ag/index/consumable/{name}.json"
            recipe = json.loads(original.read(recipe_path))
            index = json.loads(original.read(index_path))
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
            edits[recipe_path] = recipe
            edits[index_path] = index

        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as result:
            for entry in original.infolist():
                if entry.filename in edits:
                    data = json.dumps(edits[entry.filename], ensure_ascii=False, indent=2).encode("utf-8")
                else:
                    data = original.read(entry)
                result.writestr(entry, data)
            result.writestr(zipfile.ZipInfo("CFA-CREDITS.txt"), "Based on bgy_ag by 碧根果Ag\nhttps://space.bilibili.com/3546390680570138\n")
            if "README.md" not in original.namelist():
                result.writestr(zipfile.ZipInfo("README.md"), """# BgyAg's Consumables 1.0.0 in Create Fungal Apocalypse

Based on bgy_ag by 碧根果Ag (https://space.bilibili.com/3546390680570138).
This edition adjusts the recipes and balance in `data/` for CFA.
Keep this ZIP intact in the `tacz/` folder of the modpack or server.

The original license is in `LICENSE.md`.
[Original release](https://www.curseforge.com/minecraft/customization/tacz-lrtactical-bgyags-consumables)
""")


def select_additions(lock):
    selected = [entry for entry in lock["additions"] if entry["enabled"]]
    if any(entry["virus_check_required"] and entry.get("virustotal", {}).get("result") != "no-detections"
           for entry in selected):
        raise ValueError("В профиле есть файл, для которого ещё нет результата VirusTotal")
    return selected


def curse_replacements(selected):
    curse_files = {}
    for entry in selected:
        if entry["target"] != "mods":
            continue
        file = entry.get("client_curseforge")
        if file is None and entry["platform"] == "curseforge":
            file = entry
        if file is not None:
            curse_files[file["project_id"]] = (entry, file)
    return curse_files


def base_inventory(root):
    with (root / "pack/base-mods.tsv").open(encoding="utf-8", newline="") as stream:
        return {int(row["projectID"]): row for row in csv.DictReader(stream, delimiter="\t")}


def required_mods(root, lock, base_files, selected, curse_files):
    removed_ids = {row["project_id"] for row in lock["removed"]}
    expected = read_json(root / "pack/local-mods.json")
    for pid, row in base_files.items():
        if pid in removed_ids | curse_files.keys() or not row["filename"].endswith(".jar"):
            continue
        sides = ["client"]
        if row["present_on_server"] == "yes":
            sides.append("server")
        expected.append(dict(mod_ids=json.loads(row["mod_ids"]), version=row["version"], filename=row["filename"],
                             sha256=row["sha256"], source=row["source"], name=row["project"], sides=sides,
                             dependencies=row["required_jar_dependencies"]))
    for row in selected:
        if row["target"] == "mods":
            sides = ["client", "server"] if row["side"] == "both" else [row["side"]]
            expected.append({**{k: row[k] for k in ("filename", "sha256", "source", "mod_ids",
                                                    "version", "dependencies")}, "sides": sides})
    return dict(mods=expected, excluded_hashes=[row["sha256"] for pid, row in base_files.items()
                                                if pid in removed_ids])


def apply_overrides(root, target, version):
    upstream.clean(target, root / "pack/client-options.json")
    shutil.copytree(root / "overrides", target, dirs_exist_ok=True)
    upstream.patch_bcc(target, version)


def install_addition(root, entry, source, target):
    path = target / entry["target"] / entry["filename"]
    path.parent.mkdir(parents=True, exist_ok=True)
    if entry["filename"] == "bgy_ag_v1.0.0.zip":
        pack_medical(source, path, root)
    else:
        shutil.copyfile(source, path)


def configure_server_mods(instance):
    config = instance / "config"
    upstream.patch_mob_caps(config)
    configure_servercore(instance)
    # CFA resumes the overworld task only when idle and not manually paused.
    task = config / "chunky/tasks/minecraft/overworld.properties"
    task.parent.mkdir(parents=True, exist_ok=True)
    write_json(config / "chunky/config.json", {"version": 2, "continueOnRestart": False})
    task.write_text("world=minecraft:overworld\ncancelled=false\ncenter-x=0\ncenter-z=0\n"
                    "radius=4000\nshape=circle\npattern=region\nchunks=0\ntime=0\n",
                    encoding="ascii", newline="\n")


def assemble_server(root, lock, target, files, additions):
    target.mkdir()
    unpack(files[lock["base"]["server"]["filename"]], target, {"config", "defaultconfigs", "mods", "schematics"},
           {row["filename"] for row in lock["removed"]})
    apply_overrides(root, target, lock["version"])
    # Only carry over the pack's balance overrides. Let Spore generate all new tables.
    spore = (root / "pack/client-spore.toml").read_text(encoding="utf-8")
    (target / "config/sporeconfig.toml").write_text(spore + """
[Mobs.Nuckelave]
"Sets Nuckelave Max health" = 55.0

[Mobs.Inquisitor]
"Sets Inquisitor Damage" = 20.0
""", encoding="utf-8", newline="\n")
    for entry in additions:
        if entry["side"] != "client":
            logging.info("Установка на сервер: %s", entry["filename"])
            install_addition(root, entry, files[entry["filename"]], target)
    for name in SERVER_FILES:
        (target / name).write_text((root / "server" / name).read_text(encoding="utf-8"),
                                   encoding="utf-8", newline="\r\n" if name.endswith(".bat") else "\n")
    for key in ("minecraft", "forge"):
        (target / f"{key}-version.txt").write_text(f"{lock[key]}\n", encoding="ascii", newline="\n")


def checked_registry(root, server):
    snapshot = root / "pack/quest-registry.json.gz"
    registry = registry_snapshot.read(snapshot)
    if registry["fingerprint"] != registry_snapshot.fingerprint(server):
        raise ValueError("Изменились моды или рецепты. Обновите экспорт из запущенного тестового Forge.")
    return registry


def prepare_validation(root, target, inventory, registry, *, cfa_texts_only=False):
    folder = target / "config/cfa"
    folder.mkdir(parents=True, exist_ok=True)
    write_json(folder / "required-mods.json", inventory)
    for name in ("quest-registry.json.gz", "quest-id-migration.json"):
        shutil.copyfile(root / "pack" / name, folder / name)
    for name in RUNTIME_PYTHON_FILES:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / name, destination)
    report = check_quests(target, registry)
    report["localization_keys"] = check_localization(target, cfa_texts_only=cfa_texts_only)
    write_json(folder / "quest-validation.json", report)


