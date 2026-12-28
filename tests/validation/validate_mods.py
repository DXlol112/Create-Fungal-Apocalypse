"""Offline verification of the JAR payload against the independently pinned inventory."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import sys
import zipfile


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def validate(instance, side, expected):
    by_hash = {row["sha256"]: row for row in expected["mods"] if side in row["sides"]}
    if not by_hash:
        return [f"Пустой список обязательных модов для {side}"]
    excluded = set(expected["excluded_hashes"])
    found = defaultdict(list)
    errors = []
    for path in sorted((instance / "mods").glob("*.jar")):
        digest = checksum(path)
        found[digest].append(path.name)
        if digest in excluded:
            errors.append(f"Исключённый мод: {path.name}")
        elif digest not in by_hash:
            errors.append(f"Посторонний JAR или неверная версия: {path.name}")
        elif not zipfile.is_zipfile(path):
            errors.append(f"Повреждённый архив: {path.name}")
    if side == "client" and (pin := expected.get("client_tbmg")) and pin["sha256"] not in found:
        cache = instance / "config/cfa/downloads/TBMG.jar"
        if cache.is_file() and checksum(cache) == pin["sha256"] and zipfile.is_zipfile(cache):
            found[pin["sha256"]].append(cache.name)
    optional = expected.get("optional_client_hashes", []) if side == "client" else []
    for digest, row in by_hash.items():
        matches = found.get(digest, [])
        if not matches and digest not in optional:
            errors.append(f"Отсутствует: {row['filename']} ({digest})")
        elif len(matches) > 1:
            errors.append(f"Дубликат: {', '.join(matches)}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", required=True, choices=["client", "server"])
    parser.add_argument("--instance", type=Path, default=Path("."))
    args = parser.parse_args()
    expected = json.loads((args.instance / "config/cfa/required-mods.json").read_text(encoding="utf-8"))
    errors = validate(args.instance, args.side, expected)
    print("\n".join(errors) if errors else f"CFA Mod Validator: {args.side} OK")
    return bool(errors)


if __name__ == "__main__":
    sys.exit(main())
