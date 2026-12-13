"""Check the merged FTB book against its progression rules and the Forge registry."""
import argparse
from collections import Counter
from graphlib import TopologicalSorter
import json
from pathlib import Path
import re
from tools.validation import registry_snapshot
from tools.validation.quest_snbt import loads

MAIN = "start mechanical mining industry digital atomic infection final".split()
SIDE = "defense bunker_exploration medicine ground sea_air lighting tactics".split()
FIELD = "perimeter bunker_logistics incident_drills signal_network end_sortie field_power containment".split()
OPTIONAL_AFTER = dict(defense="industry", bunker_exploration="start", medicine="start", ground="mechanical",
                      sea_air="mechanical", lighting="start", tactics="industry", perimeter="start",
                      bunker_logistics="start", incident_drills="start", signal_network="mechanical",
                      end_sortie="mining", field_power="industry", containment="industry")
GROUPS = ("0CFA010000000001", "0CFA010000000002", "0CFA010000000003")


def read_book(instance):
    root = instance / "config/ftbquests/quests"
    return {p.stem: loads(p.read_text(encoding="utf-8")) for p in sorted((root / "chapters").glob("*.snbt"))}


def validate_definitions(chapters, items, entities, outputs):
    definitions = set(GROUPS)
    quests = {}
    warnings = set()
    errors = []

    def register(obj, location):
        identifier = obj["id"]
        if (not re.fullmatch(r"[0-7][a-fA-F0-9]{15}", identifier) or int(identifier, 16) == 0
                or identifier.upper() in definitions):
            errors.append(f"{location}: недействительный или повторный ID {identifier}")
        definitions.add(identifier.upper())

    def item(stack, location, *, required=False, practical=False):
        if not stack and not required:
            return
        identifier = stack.get("id") if isinstance(stack, dict) else stack
        if isinstance(stack, dict) and (type(stack.get("Count", 1)) is not int or stack.get("Count", 1) <= 0):
            errors.append(f"{location}: недействительное количество предметов")
        if (not isinstance(identifier, str) or not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", identifier)
                or identifier in {"minecraft:air", "ftbquests:missing_item"} or identifier not in items):
            errors.append(f"{location}: неизвестный предмет {identifier}")
        elif practical and identifier not in outputs:
            warnings.add(f"{identifier}: проверить добычу, лут или динамический рецепт")

    for name, chapter in chapters.items():
        register(chapter, name)
        item(chapter.get("icon"), name)
        for quest in chapter["quests"]:
            location = f"{name}/{quest['id']}"
            register(quest, location)
            quests[quest["id"]] = quest
            item(quest.get("icon"), location)
            for task in quest["tasks"]:
                register(task, location)
                item(task.get("icon"), location)
                if task.get("count", 1) <= 0 or task.get("value", 1) <= 0:
                    errors.append(f"{location}: недействительное количество")
                if task["type"] == "item":
                    item(task.get("item"), location, required=True, practical=True)
                elif task["type"] == "kill" and task["entity"] not in entities:
                    errors.append(f"{location}: неизвестная сущность {task['entity']}")
            for reward in quest.get("rewards", []):
                register(reward, location)
                item(reward.get("icon"), location)
                if reward.get("count", 1) <= 0 or reward.get("xp", 1) <= 0:
                    errors.append(f"{location}: недействительная награда")
                if reward["type"] == "item":
                    item(reward.get("item"), location, required=True)
                elif reward["type"] not in {"xp", "custom"}:
                    errors.append(f"{location}: непроверенный тип награды {reward['type']}")
    if errors:
        raise ValueError("\n".join(errors))
    return quests, warnings


def validate_progression(chapters, quests):
    expected = {f"cfa_{slug}" for slug in MAIN + SIDE + FIELD}
    missing = sorted(expected - chapters.keys())
    if missing:
        raise ValueError("Отсутствуют обязательные главы: " + ", ".join(missing))
    unexpected = sorted(chapters.keys() - expected)
    if unexpected:
        raise ValueError("Неожиданные главы: " + ", ".join(unexpected))

    graph = {qid: q.get("dependencies", []) for qid, q in quests.items()}
    errors = []
    for qid, deps in graph.items():
        for dep in deps:
            if dep not in quests:
                errors.append(f"{qid}: отсутствует зависимость {dep}")
    if errors:
        raise ValueError("\n".join(errors))
    order = list(TopologicalSorter(graph).static_order())
    counts = Counter()
    optional = set()
    previous = None
    milestones = {}
    for branch, group_id in zip((MAIN, SIDE, FIELD), GROUPS):
        for idx, slug in enumerate(branch):
            name = "cfa_" + slug
            chapter = chapters[name]
            if chapter.get("group") != group_id or chapter.get("filename") != name:
                errors.append(f"{name}: неверная группа или имя файла")
            groups = {}
            for q in chapter["quests"]:
                label = q.get("subtitle", "").removeprefix("{cfa.quest.type.").removesuffix("}")
                groups.setdefault(label, []).append(q)
                counts[label] += 1
                checks = [t["type"] == "checkmark" for t in q["tasks"]]
                if not checks or (label == "info" and not all(checks)) or (label != "info" and any(checks)):
                    errors.append(f"{name}/{q['id']}: неверный тип задачи")
                if label in ("info", "side") or branch == SIDE:
                    optional.add(q["id"])
            if (chapter.get("order_index") != idx or not chapter.get("hide_quest_until_deps_complete")
                    or not all(groups.get(label) for label in ("main", "side", "info"))):
                errors.append(f"{name}: порядок, видимость или типы заданий")
            if branch == MAIN:
                finals = groups.get("final", [])
                required = {q["id"] for q in groups.get("main", [])}
                if len(finals) != 1 or set(graph[finals[0]["id"]]) != required:
                    errors.append(f"{name}: неверные зависимости итогового задания")
                    continue
                # Every path into a later chapter must descend from the previous milestone.
                reachable = {previous} if previous else set()
                for qid in order:
                    if reachable.intersection(graph[qid]):
                        reachable.add(qid)
                if previous and any(q["id"] not in reachable for q in chapter["quests"]):
                    errors.append(f"{name}: задание доступно до завершения предыдущей главы")
                previous = finals[0]["id"]
                milestones[slug] = previous
            else:
                local_ids = {q["id"] for q in chapter["quests"]}
                entry = milestones.get(OPTIONAL_AFTER[slug])
                if entry is None:
                    errors.append(f"{name}: отсутствует итог основной главы")
                    continue
                unlocked = {entry}
                for qid in order:
                    if qid in local_ids and set(graph[qid]) and set(graph[qid]) <= unlocked:
                        unlocked.add(qid)
                if not local_ids <= unlocked:
                    errors.append(f"{name}: неверное условие открытия побочной главы")
    completed = set()
    for qid in order:
        if qid not in optional and set(graph[qid]) <= completed:
            completed.add(qid)
    if previous not in completed:
        errors.append("Основную кампанию невозможно завершить без побочных заданий")
    if errors:
        raise ValueError("\n".join(errors))
    return counts


def make_report(chapters, quests, counts, warnings, outputs):
    expected_items = {}
    targets = {"structure": set(), "dimension": set(), "kill": set()}
    for q in quests.values():
        for obj in [*q["tasks"], *q.get("rewards", [])]:
            if obj["type"] == "item":
                stack = obj["item"]
                expected_items[obj["id"]] = stack["id"] if isinstance(stack, dict) else stack
            elif obj["type"] in targets:
                field = "entity" if obj["type"] == "kill" else obj["type"]
                targets[obj["type"]].add(obj[field])
    return dict(chapters=len(chapters), quests=len(quests), cfa_types=dict(counts),
                registry_checked=True, warnings=sorted(warnings), quest_ids=sorted(quests), item_ids=expected_items,
                targets={k: sorted(v) for k, v in targets.items()},
                recipe_outputs=sorted(set(expected_items.values()) & outputs))


def check(instance, registry=None):
    if registry is None:
        registry = registry_snapshot.read(instance / "config/cfa/quest-registry.json.gz")
    chapters = read_book(instance)
    group_file = instance / "config/ftbquests/quests/chapter_groups.snbt"
    groups = loads(group_file.read_text(encoding="utf-8"))["chapter_groups"]
    if tuple(group["id"] for group in groups) != GROUPS:
        raise ValueError("Неверный состав или порядок групп книги заданий")
    items = set(registry["items"])
    entities = set(registry["entities"])
    outputs = {item for _, item in registry["recipes"]}
    quests, warnings = validate_definitions(chapters, items, entities, outputs)
    counts = validate_progression(chapters, quests)
    return make_report(chapters, quests, counts, warnings, outputs)


def check_saved_report(instance):
    path = instance / "config/cfa/quest-validation.json"
    if not path.is_file():
        raise ValueError(f"Отсутствует отчёт о квестах подготовленного профиля: {path.name}")
    saved = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(saved, dict):
        raise ValueError(f"Некорректный отчёт о квестах: {path.name}")
    changed = [key for key, value in check(instance).items() if saved.get(key) != value]
    if changed:
        raise ValueError("Отчёт о квестах расходится с подготовленным профилем: " + ", ".join(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, default=Path("."))
    parser.add_argument("--registry", type=Path)
    args = parser.parse_args()
    registry = json.loads(args.registry.read_text(encoding="utf-8")) if args.registry else None
    result = check(args.instance, registry)
    print(json.dumps({k: v for k, v in result.items() if not k.endswith("_ids") and k != "recipe_outputs"},
                     ensure_ascii=False, indent=2))
