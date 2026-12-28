"""Stage an upgrade in a new directory from a separately prepared, validated instance."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import tempfile
from tests.validation.validate_mods import validate
from tests.validation.validate_quests import check_saved_report, read_book
from tools.instance.client_options import read_options, without_voice_bindings, write_options
from tools.instance.publish_directory import publish
from tools.instance.server_world import configure_servercore, read_world_name
from tools.validation.quest_snbt import loads

CLIENT_DATA = ("saves", "servers.dat", "servers.dat_old", "screenshots", "resourcepacks", "shaderpacks",
               "journeymap", "XaeroWaypoints", "XaeroWorldMap", "local", "patchouli_data.json",
               "config/jei/world", "config/ftbchunks-client.snbt", "config/oculus.properties",
               "config/embeddium-options.json", "config/xenon-options.json")
CHUNKY_TASKS = "config/chunky/tasks"
SERVER_DATA = ("whitelist.json", "ops.json", "banned-ips.json", "banned-players.json", "server.properties",
               "user_jvm_args.txt", "eula.txt", "backup.toml", "backups", CHUNKY_TASKS)
PROGRESS_FIELD = re.compile(
    r"""(?<![\w])(?P<quote>["']?)(?P<field>task_progress|started|completed|repeatable|completion_count|"""
    r"""claimed_rewards|pinned_quests)(?P=quote)\s*:\s*(?P<data>\{[^{}]*\}|\[[^\[\]]*\])"""
    r"""|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\#[^\n]*"""
)


def copy_path(src, dst, *, skip=None):
    if src.is_symlink() or getattr(src, "is_junction", lambda: False)():
        raise ValueError(f"Ссылка требует отдельного переноса: {src}")
    if src.is_dir():
        dst.mkdir(parents=True, exist_ok=True)
        for child in src.iterdir():
            if child != skip:
                copy_path(child, dst / child.name, skip=skip)
    elif src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def same_objective(before, after):
    cosmetic = {"id", "icon", "title"}
    return ({k: v for k, v in before.items() if k not in cosmetic}
            == {k: v for k, v in after.items() if k not in cosmetic})


def remap_progress(source, aliases):
    def replace(match):
        field = match["field"]
        if field is None:
            return match[0]

        def remap(key):
            prefix, sep, identifier = key.rpartition(":")
            return prefix + sep + aliases.get(identifier.upper(), identifier)

        data = loads(match["data"])
        keys = {key: remap(key) for key in data}
        if all(key == target for key, target in keys.items()):
            return match[0]
        if field == "pinned_quests":
            result = json.dumps(list(dict.fromkeys(keys.values())))
        else:
            merge = min if field in {"started", "completed", "claimed_rewards"} else max
            migrated = {}
            for key, value in data.items():
                target = keys[key]
                migrated[target] = merge(migrated.get(target, value), value)
            suffix = "" if field == "completion_count" else "L"
            result = "{" + ", ".join(f'{json.dumps(key)}: {value}{suffix}' for key, value in migrated.items()) + "}"
        return match[0][:match.start("data") - match.start()] + result

    return PROGRESS_FIELD.sub(replace, source)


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
            previous_tasks, tasks = before["tasks"], after["tasks"]
            if len(previous_tasks) != len(tasks) or not all(
                same_objective(a, b) for a, b in zip(previous_tasks, tasks)
            ):
                continue
            aliases[before["id"]] = after["id"]
            for group in ("tasks", "rewards"):
                targets = after.get(group, [])
                previous = before.get(group, [])
                if len(previous) == len(targets):
                    for a, b in zip(previous, targets):
                        if b["id"].startswith("4FAD") and same_objective(a, b):
                            aliases[a["id"]] = b["id"]
    for world in worlds:
        for path in (world / "ftbquests").rglob("*.snbt"):
            original = path.read_text(encoding="utf-8")
            updated = remap_progress(original, aliases)
            if updated != original:
                loads(updated)
                path.write_text(updated, encoding="utf-8")


def removed_world_mods(old, inventory, side):
    previous = old / "config/cfa/required-mods.json"
    if not previous.is_file():
        return set()

    def ids(profile):
        return {mod for row in profile["mods"] if side in row["sides"] for mod in row.get("mod_ids", [])}

    removed = ids(json.loads(previous.read_text(encoding="utf-8"))) - ids(inventory)
    return removed & {"vs_eureka", "valkyrien_space_war"}


def upgrade(old, prepared, output, side, *, allow_removed_mods=False):
    output = output.absolute()
    roots = [old.resolve(), prepared.resolve(), output.parent.resolve() / output.name]
    if any(a.is_relative_to(b) for i, a in enumerate(roots) for j, b in enumerate(roots) if i != j):
        raise ValueError("Исходный, подготовленный и новый профили должны находиться в отдельных каталогах")
    old, prepared, output = roots
    if os.path.lexists(output) or not (old / "mods").is_dir():
        raise ValueError("Нужны существующий профиль и новый каталог назначения")
    inventory = json.loads((prepared / "config/cfa/required-mods.json").read_text(encoding="utf-8"))
    errors = validate(prepared, side, inventory)
    if errors:
        raise ValueError("\n".join(errors))
    paths = list(CLIENT_DATA if side == "client" else SERVER_DATA)
    if side == "server":
        world = read_world_name(old)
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
    has_world = (old / world / "level.dat").is_file() if side == "server" else any(
        (old / "saves").glob("*/level.dat"))
    if has_world and not allow_removed_mods and (removed := removed_world_mods(old, inventory, side)):
        raise ValueError(f"В новом профиле нет {', '.join(sorted(removed))}. При загрузке мира могут исчезнуть "
                         "предметы и сущности. Сохраните исходный профиль. Для переноса копии с этим риском "
                         "повторите команду с --allow-removed-mods.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".cfa-update-") as tmp:
        stage = Path(tmp) / "instance"
        # An empty task directory also means the first-start task must stay absent.
        skip = prepared / CHUNKY_TASKS if side == "server" and (old / CHUNKY_TASKS).is_dir() else None
        copy_path(prepared, stage, skip=skip)
        for relative in dict.fromkeys(paths):
            if (old / relative).exists():
                copy_path(old / relative, stage / relative)
        if side == "client":
            options = read_options(stage / "options.txt")
            options.update(without_voice_bindings(read_options(old / "options.txt")))
            write_options(stage / "options.txt", options)
        else:
            configure_servercore(stage)
        worlds = (stage / "saves").glob("*") if side == "client" else [stage / world]
        migrate_quest_data(old, stage, worlds)
        check_saved_report(stage)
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
    parser.add_argument("--allow-removed-mods", action="store_true",
                        help="перенести копию мира после удаления Eureka или Space War с риском потери их содержимого")
    options = parser.parse_args()
    upgrade(options.old, options.prepared, options.output, options.side, allow_removed_mods=options.allow_removed_mods)
