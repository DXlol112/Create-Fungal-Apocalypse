"""Refresh the quest dependency tables in the Russian progression guide."""
import argparse
import json
from pathlib import Path
import re

from tests.validation.validate_quests import read_book


ROOT = Path(__file__).resolve().parents[2]
TABLE = re.compile(r"^(<!-- quest-table:(cfa_[a-z_]+) -->)\n\n(?:\|[^\n]*\n)+", re.MULTILINE)


def render_table(chapter, language):
    rows = ["| ID квеста | Цель | Предшественники |", "|---|---|---|"]
    for quest in chapter["quests"]:
        title = quest.get("title")
        if title:
            target = language.get(title.removeprefix("{").removesuffix("}"), title)
        else:
            task = quest["tasks"][0]
            kind = task["type"]
            value = task.get("entity" if kind == "kill" else kind, kind)
            target = value["id"] if isinstance(value, dict) else value
        target = target.replace("|", r"\|").replace("\n", "<br>")
        dependencies = ", ".join(f"`{dep}`" for dep in quest.get("dependencies", []))
        rows.append(f"| `{quest['id']}` | {target} | {dependencies} |")
    return "\n".join(rows) + "\n"


def refresh(text, chapters, language):
    expected = {name for name in chapters if name.startswith("cfa_")}
    markers = [match[2] for match in TABLE.finditer(text)]
    if set(markers) != expected or len(markers) != len(expected):
        raise ValueError("В справочнике должны быть отдельные таблицы всех глав CFA")
    return TABLE.sub(lambda match: f"{match[1]}\n\n{render_table(chapters[match[2]], language)}", text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="проверить актуальность таблиц без перезаписи")
    args = parser.parse_args()
    overrides = ROOT / "overrides"
    language = json.loads((overrides / "kubejs/assets/cfa/lang/ru_ru.json").read_text(encoding="utf-8"))
    guide = ROOT / "docs/QUEST_PROGRESSION.md"
    current = guide.read_text(encoding="utf-8")
    updated = refresh(current, read_book(overrides), language)
    if updated != current:
        if args.check:
            parser.exit(1, "Таблицы квестов устарели. Выполните python -m tools.validation.quest_docs.\n")
        guide.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
