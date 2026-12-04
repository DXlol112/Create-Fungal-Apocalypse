"""Resolve the world directory name for server backups and profile upgrades."""
from pathlib import Path


def read_world_name(instance, *, override=None):
    name = "world"
    properties = instance / "server.properties"
    if override is not None:
        name = override
    elif properties.is_file():
        for line in properties.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip() == "level-name":
                name = value.strip()
    if not name or Path(name).name != name or name in (".", "..") or any(c in name for c in "/\\:"):
        raise ValueError("Некорректное имя мира")
    return name
