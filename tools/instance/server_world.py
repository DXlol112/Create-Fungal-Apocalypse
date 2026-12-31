"""Read the Java properties used by Minecraft, backup and profile upgrades."""
import os
from pathlib import Path
import re
import unicodedata

DEFAULT_DISTANCE = 8


def unescape(value):
    def decode(match):
        char = match[1]
        if char.startswith("u"):
            if len(char) != 5:
                raise ValueError("Некорректная Unicode-последовательность в server.properties")
            return chr(int(char[1:], 16))
        return {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}.get(char, char)

    text = re.sub(r"\\(u[0-9a-fA-F]{4}|.)", decode, value)
    return text.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "surrogatepass")


def properties_lines(text):
    """Yield the original physical lines and decoded key/value for each logical line."""
    lines = iter(re.split(r"\r\n|\n|\r", text))
    for raw in lines:
        line = raw.lstrip(" \t\f")
        if not line or line.startswith(("#", "!")):
            yield raw, None, None
            continue
        while (len(line) - len(line.rstrip("\\"))) % 2:
            continuation = next(lines, "")
            raw += "\n" + continuation
            line = line[:-1] + continuation.lstrip(" \t\f")
        match = re.fullmatch(r"((?:\\.|[^\\\s:=])*)[ \t\f]*(?:[:=][ \t\f]*)?(.*)", line, re.DOTALL)
        if not match:
            raise ValueError("Некорректная строка server.properties")
        yield raw, unescape(match[1]), unescape(match[2])


def validate_world_name(name):
    if (not name.strip() or Path(name).name != name or name in (".", "..")
            or any(c in "/\\:" or unicodedata.category(c) in {"Cc", "Cs"} for c in name)):
        raise ValueError("Введите имя папки мира без пути, разделителей и управляющих символов.")
    if os.name == "nt":
        if hasattr(os.path, "isreserved"):
            invalid = os.path.isreserved(name)
        else:  # Python 3.11–3.12
            invalid = Path(name).is_reserved() or name.endswith((" ", ".")) or any(c in '<>"|?*' for c in name)
        if invalid:
            raise ValueError("Укажите допустимое имя папки Windows без точки или пробела в конце.")
    return name


def read_server_properties(instance):
    path = instance / "server.properties"
    if not path.is_file():
        return {}
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = path.read_text(encoding="latin-1")
    return {key: value for _, key, value in properties_lines(text) if key is not None}


def read_world_name(instance, *, override=None):
    if override is None:
        override = read_server_properties(instance).get("level-name", "world")
    return validate_world_name(override)


def _servercore_section(text, name):
    sections = list(re.finditer(rf"(?ms)^{name}:\n.*?(?=^[^\s#]|\Z)", text))
    if len(sections) != 1:
        raise ValueError(f"В ServerCore ожидается одна секция {name}")
    return sections[0]


def configure_servercore(instance):
    settings = read_server_properties(instance)
    view = int(settings.get("view-distance", DEFAULT_DISTANCE))
    simulation = int(settings.get("simulation-distance", DEFAULT_DISTANCE))
    path = instance / "config/servercore/config.yml"
    text = path.read_text(encoding="utf-8")
    section = _servercore_section(text, "features")
    features, count = re.subn(r"(?m)^  disable-spawn-chunks: (?:true|false)$",
                              "  disable-spawn-chunks: true", section[0])
    if count != 1:
        raise ValueError("В ServerCore ожидается один параметр features.disable-spawn-chunks")
    text = text[:section.start()] + features + text[section.end():]
    section = _servercore_section(text, "dynamic")
    dynamic = section[0]
    changes = {
        r"  enabled: (?:true|false)": "  enabled: true",
        r"  target-mspt: \d+": "  target-mspt: 35",
    }
    # Keep combat, factories and tracked vehicles simulated under load.
    for setting, low, high in (("MOBCAP_PERCENTAGE", 100, 100),
                               ("SIMULATION_DISTANCE", simulation, simulation),
                               ("VIEW_DISTANCE", max(5, simulation), view)):
        key = f"    - setting: '{setting}'"
        changes[key + r"\n      max: \d+\n      min: \d+"] = f"{key}\n      max: {high}\n      min: {min(low, high)}"
    if "    - setting: 'CHUNK_TICK_DISTANCE'" in dynamic:
        changes[r"    - setting: 'CHUNK_TICK_DISTANCE'\n      max: \d+\n      min: \d+"] = (
            f"    - setting: 'CHUNK_TICK_DISTANCE'\n      max: {max(10, simulation)}\n      min: {simulation}"
        )
    for pattern, replacement in changes.items():
        dynamic, count = re.subn(rf"(?m)^{pattern}$", replacement, dynamic)
        if count != 1:
            raise ValueError(f"Изменилась секция dynamic ServerCore: {pattern}")
    path.write_text(text[:section.start()] + dynamic + text[section.end():], encoding="utf-8", newline="\n")
