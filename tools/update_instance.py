"""Stage an upgrade in a new directory from a separately prepared, validated instance."""
import argparse
import json
import re
from pathlib import Path
import shutil
import tempfile
from validate_mods import validate
from validate_quests import check, read_book
from quest_snbt import loads
from publish_directory import publish

CLIENT_DATA = ("saves", "servers.dat", "servers.dat_old", "screenshots", "resourcepacks", "shaderpacks",
               "journeymap", "XaeroWaypoints", "XaeroWorldMap", "local", "patchouli_data.json",
               "config/jei/world", "config/ftbchunks-client.snbt", "config/oculus.properties",
               "config/embeddium-options.json", "config/xenon-options.json")
SERVER_DATA = ("whitelist.json", "ops.json", "banned-ips.json", "banned-players.json", "server.properties",
               "user_jvm_args.txt", "eula.txt", "backup.toml", "backups")


def copy_path(src, dst):
    if src.is_symlink() or getattr(src, "is_junction", lambda: False)():
        raise ValueError(f"Ссылка требует отдельного переноса: {src}")
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        for child in src.iterdir():
            copy_path(child, dst / child.name)
    elif src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def settings(path):
    if not path.is_file():
        return {}
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition(":")
        if sep:
            values[key] = value
    return values


def migrate_quest_data(old, stage, worlds):
    aliases = json.loads((stage / "config/cfa/quest-id-migration.json").read_text(encoding="utf-8"))
    old_book = read_book(old)
    for name, chapter in read_book(stage).items():
        if not name.startswith("cfa_") or name not in old_book:
            continue
        legacy = old_book[name]
        aliases[legacy["id"]] = chapter["id"]
        titled = {q["title"]: q for q in chapter["quests"] if q.get("title")}
        for before in legacy["quests"]:
            after = titled.get(before.get("title"))
            if not after or not after["id"].startswith("4FAD"):
                continue
            aliases[before["id"]] = after["id"]
            for group in ("tasks", "rewards"):
                targets = [obj for obj in after.get(group, []) if obj["id"].startswith("4FAD")]
                previous = before.get(group, [])
                if len(previous) == len(targets):
                    for a, b in zip(previous, targets):
                        aliases[a["id"]] = b["id"]
    token = re.compile(r"(?<![A-Fa-f0-9])[A-Fa-f0-9]{16}(?![A-Fa-f0-9])")
    for world in worlds:
        for path in (world / "ftbquests").rglob("*.snbt"):
            original = path.read_text(encoding="utf-8")
            updated = token.sub(lambda m: aliases.get(m[0].upper(), m[0]), original)
            if updated != original:
                loads(updated)
                path.write_text(updated, encoding="utf-8")


def upgrade(old, prepared, output, side):
    roots = [p.resolve() for p in (old, prepared, output)]
    if any(a.is_relative_to(b) for i, a in enumerate(roots) for j, b in enumerate(roots) if i != j):
        raise ValueError("Исходный, подготовленный и новый профили должны находиться в отдельных каталогах")
    old, prepared, output = roots
    if output.exists() or not (old / "mods").is_dir():
        raise ValueError("Нужны существующий профиль и новый каталог назначения")
    inventory = json.loads((prepared / "config/cfa/required-mods.json").read_text(encoding="utf-8"))
    errors = validate(prepared, side, inventory)
    if errors:
        raise ValueError("\n".join(errors))
    paths = list(CLIENT_DATA if side == "client" else SERVER_DATA)
    if side == "server":
        world = "world"
        for line in (old / "server.properties").read_text(encoding="utf-8").splitlines():
            if line.startswith("level-name="):
                world = line.split("=", 1)[1]
        if not world or Path(world).name != world or world in (".", "..") or any(c in world for c in "/\\:"):
            raise ValueError("Некорректное имя мира")
        paths.append(world)
        if (old / "backup.toml").is_file():
            import tomllib
            cfg = tomllib.loads((old / "backup.toml").read_text(encoding="utf-8"))
            backups = Path(cfg["backup"]["directory"])
            if not backups.is_absolute():
                resolved = (old / backups).resolve()
                if not resolved.is_relative_to(old) or resolved == old:
                    raise ValueError("Проверьте относительный путь к резервным копиям")
                paths.append(str(backups))
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".cfa-update-") as tmp:
        stage = Path(tmp) / "instance"
        copy_path(prepared, stage)
        for relative in dict.fromkeys(paths):
            if (old / relative).exists():
                copy_path(old / relative, stage / relative)
        if side == "client":
            values = settings(stage / "options.txt")
            for key, value in settings(old / "options.txt").items():
                if key.startswith("key_key.") and any(s in key for s in ("voice_chat", "voicechat", "push_to_talk", "mute_microphone", "whisper")):
                    continue
                values[key] = value
            (stage / "options.txt").write_text("".join(f"{k}:{v}\n" for k,v in values.items()), encoding="utf-8")
        worlds = (stage / "saves").glob("*") if side == "client" else [stage / world]
        migrate_quest_data(old, stage, worlds)
        check(stage)
        errors = validate(stage, side, inventory)
        if errors:
            raise ValueError("\n".join(errors))
        publish(stage, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", required=True, type=Path)
    parser.add_argument("--prepared", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--side", required=True, choices=["client", "server"])
    options = parser.parse_args()
    upgrade(options.old, options.prepared, options.output, options.side)
