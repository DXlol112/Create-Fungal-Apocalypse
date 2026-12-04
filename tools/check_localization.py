"""Check quest text, Patchouli page structure and translation placeholders after merging."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import zipfile
from quest_snbt import loads


def placeholders(text):
    return Counter(re.findall(r"%(?:\d+\$)?[sdf]|%[.]\d+f", text))


def check(instance, *, cfa_texts_only=False):
    assets = instance / "kubejs/assets"
    langs = {lang: json.loads((assets / f"cfa/lang/{lang}.json").read_text(encoding="utf-8"))
             for lang in ("ru_ru", "en_us")}
    en, ru = langs["en_us"], langs["ru_ru"]
    if en.keys() != ru.keys():
        raise ValueError(f"Нет пары перевода: {en.keys() ^ ru.keys()}")
    for key in en:
        if not ru[key].strip() or not en[key].strip() or placeholders(en[key]) != placeholders(ru[key]):
            raise ValueError(f"Перевод или подстановки: {key}")
        if not re.search("[А-Яа-яЁё]", ru[key]):
            raise ValueError(f"Проверьте перевод: {key}")

    def visit(value):
        if isinstance(value, dict):
            for field, part in value.items():
                if field in ("description", "title", "subtitle") and isinstance(part, (str, list)):
                    for s in [part] if isinstance(part, str) else part:
                        if isinstance(s, str) and s.strip():
                            if not s.startswith("{") or s[1:-1] not in en:
                                raise ValueError(f"Нет локализованного текста: {s}")
                else:
                    visit(part)
        elif isinstance(value, list):
            for entry in value:
                visit(entry)

    quests = instance / "config/ftbquests/quests"
    paths = (quests / "chapters").glob("cfa_*.snbt") if cfa_texts_only else quests.rglob("*.snbt")
    for path in paths:
        visit(loads(path.read_text(encoding="utf-8")))
    if cfa_texts_only:
        groups = loads((quests / "chapter_groups.snbt").read_text(encoding="utf-8"))
        visit([group for group in groups["chapter_groups"] if group["id"].startswith("0CFA")])
    book = assets / "cfa/patchouli_books/field_manual"
    for p in (book / "en_us").rglob("*.json"):
        relative = p.relative_to(book / "en_us")
        pair = [json.loads((book / lang / relative).read_text(encoding="utf-8")) for lang in langs]
        if pair[0].keys() != pair[1].keys() or len(pair[0].get("pages", [])) != len(pair[1].get("pages", [])):
            raise ValueError(f"Структура перевода книги: {relative}")
    if cfa_texts_only:
        return len(en)
    for jar in (instance / "mods").glob("*.jar"):
        if not jar.name.startswith(("ftb-", "create_quarry-", "vfl_")):
            continue
        with zipfile.ZipFile(jar) as archive:
            for name in archive.namelist():
                if not re.fullmatch(r"assets/(ftb\w+|vfl|create_quarry)/lang/en_us\.json", name):
                    continue
                english = json.loads(archive.read(name))
                localized = name.replace("en_us.json", "ru_ru.json")
                russian = json.loads(archive.read(localized)) if localized in archive.namelist() else {}
                patch = instance / "kubejs" / localized
                if patch.is_file():
                    russian.update(json.loads(patch.read_text(encoding="utf-8")))
                for key, text in english.items():
                    if not russian.get(key, "").strip() or placeholders(text) != placeholders(russian[key]):
                        raise ValueError(f"{jar.name}: {key}")
    return len(en)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, default=Path("."))
    parser.add_argument("--cfa-texts-only", action="store_true")
    args = parser.parse_args()
    print(f"CFA: {check(args.instance, cfa_texts_only=args.cfa_texts_only)} пар перевода")
