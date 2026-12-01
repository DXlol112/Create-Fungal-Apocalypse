"""Assemble a local client export and dedicated server from pinned files."""

import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
from tempfile import TemporaryDirectory
import urllib.request
import zipfile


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
            if member.is_dir() or path.parts[0] not in roots or path.name in excluded or path.name.endswith(".disabled"):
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
                result.writestr(entry.filename, data)
            result.writestr("CFA-CREDITS.txt", "Based on bgy_ag by 碧根果Ag\nhttps://space.bilibili.com/3546390680570138\n")


def build(lock, output, cache):
    base = lock["base"]
    selected = [entry for entry in lock["additions"] if entry["enabled"]]
    if any(entry["virus_check_required"] and entry.get("virustotal", {}).get("result") != "no-detections"
           for entry in selected):
        raise ValueError("В профиле есть файл, для которого ещё нет результата VirusTotal")

    client_zip = fetch(base["client"], cache)
    server_zip = fetch(base["server"], cache)
    with zipfile.ZipFile(client_zip) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    removed_ids = {row["project_id"] for row in lock["removed"]}
    removed_names = {row["filename"] for row in lock["removed"]}
    curse_files = {entry["project_id"]: entry for entry in selected if
                   entry["platform"] == "curseforge" and entry["target"] == "mods"}
    reused = [row for row in manifest["files"] if row["projectID"] not in removed_ids | curse_files.keys()]
    reused.extend({"projectID": row["project_id"], "fileID": row["file_id"], "required": True}
                  for row in curse_files.values())
    manifest.update(name="Create: Fungal Apocalypse", author="DXlol112", version=lock["version"], files=reused)
    manifest["minecraft"]["modLoaders"][0]["id"] = f"forge-{lock['forge']}"

    client = output / "client"
    server = output / "server"
    client.mkdir(parents=True)
    server.mkdir()
    unpack(client_zip, client, {"overrides"}, removed_names)
    unpack(server_zip, server, {"config", "defaultconfigs", "mods", "schematics"}, removed_names)
    overrides = client / "overrides"
    for target in (overrides, server):
        shutil.copytree(ROOT / "overrides", target, dirs_exist_ok=True)
    menu = overrides / "config" / "fancymenu" / "options.txt"
    content = menu.read_text(encoding="utf-8")
    menu.write_text(content.replace("custom_window_title = 'The Fungal Infection'",
                                    "custom_window_title = 'Create: Fungal Apocalypse'"), encoding="utf-8")
    (overrides / "options.txt").write_text("lang:ru_ru\n", encoding="utf-8")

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
        if entry["side"] != "client":
            install(entry, server)
        if entry["side"] != "server" and entry["project_id"] not in curse_files:
            install(entry, overrides)
        if entry["side"] == "server" and entry["project_id"] in curse_files:
            manifest["files"] = [row for row in manifest["files"] if row["projectID"] != entry["project_id"]]

    for item in (ROOT / "server").iterdir():
        if item.is_file() and not item.name.startswith("."):
            (server / item.name).write_text(item.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    (server / "forge-version.txt").write_text(f"{lock['forge']}\n", encoding="ascii", newline="\n")
    write_json(client / "manifest.json", manifest)
    write_json(output / "medical-changes.json", medical_report)
    with (ROOT / "pack" / "base-mods.tsv").open(encoding="utf-8", newline="") as index:
        base_files = {int(row["projectID"]): row for row in csv.DictReader(index, delimiter="\t")}
    client_files = [curse_files[row["projectID"]]["filename"] if row["projectID"] in curse_files
                    else base_files[row["projectID"]]["filename"] for row in manifest["files"]]
    client_files.extend(item.name for item in (overrides / "mods").glob("*.jar"))
    server_files = [item.name for item in (server / "mods").glob("*.jar")]
    for role, filenames in (("client", client_files), ("server", server_files)):
        (output / f"{role}-files.txt").write_text("\n".join(sorted(filenames, key=str.casefold)) + "\n", encoding="utf-8")
    for instance, path in (("client", client), ("server", server)):
        shutil.make_archive(str(output / f"Create-Fungal-Apocalypse-{instance}"), "zip", path)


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
    with TemporaryDirectory(prefix="cfa-", dir=output.parent) as temp:
        result = Path(temp) / "build"
        build(read_json(ROOT / "pack" / "files.lock.json"), result, cache)
        result.rename(output)
    print(output)


if __name__ == "__main__":
    main()
