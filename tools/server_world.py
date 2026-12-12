"""Read the Java properties used by Minecraft, backup and profile upgrades."""
from pathlib import Path
import re
import unicodedata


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
    return name


def read_world_name(instance, *, override=None):
    if override is not None:
        return validate_world_name(override)
    path = instance / "server.properties"
    name = "world"
    if path.is_file():
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")
        for _, key, value in properties_lines(text):
            if key == "level-name":
                name = value
    return validate_world_name(name)
