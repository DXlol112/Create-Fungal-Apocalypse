"""Interactive setup using the exact templates shipped in the Linux installer."""
import re

from tools.instance.server_world import properties_lines, validate_world_name


def ask(label, default, parse=str, *, display=None, preserve_spaces=False):
    while True:
        try:
            raw = input(f"{label} [{default if display is None else display}] ")
        except (EOFError, KeyboardInterrupt):
            raise SystemExit("Установка отменена.") from None
        try:
            if not raw.strip():
                return parse(default)
            return parse(raw if preserve_spaces else raw.strip())
        except ValueError as error:
            print(error)


def integer(label, default, minimum, maximum=2**31 - 1):
    def parse(value):
        if not re.fullmatch(r"[0-9]+", value) or not minimum <= int(value) <= maximum:
            raise ValueError(f"Введите целое число от {minimum} до {maximum}.")
        return str(int(value))

    return ask(label, default, parse)


def choice(label, default, names):
    aliases = {alias: key for i, (key, name) in enumerate(names.items(), 1)
               for alias in (str(i), key, name)}
    def parse(value):
        if value.lower() not in aliases:
            raise ValueError("Введите номер или название одного из вариантов.")
        return aliases[value.lower()]

    menu = ", ".join(f"{i} — {name}" for i, name in enumerate(names.values(), 1))
    return ask(f"{label} ({menu})", default, parse, display=names[default])


# Match complete JVM argument tokens. Leave quoted system properties and comments intact.
TOKEN = re.compile(r"""#[^\n]*|(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s#'"]+)+""")
HEAP = re.compile(r"-Xm([sx])(\d+)([kmgt]?)", re.I)


def heap_options(jvm):
    result = {}
    for token in TOKEN.finditer(jvm):
        arg = token[0].strip("\"'")
        if match := HEAP.fullmatch(arg):
            size = int(match[2]) * 1024 ** (" kmgt".index(match[3].lower() or " "))
            result[match[1].lower()] = (arg, size)
    return result


def escape_value(value):
    out = []
    for i, c in enumerate(value):
        if c in "\\:=#!" or (i == 0 and c == " "):
            out.append("\\" + c)
        elif not 32 <= ord(c) <= 126:
            encoded = c.encode("utf-16-be")
            out.extend(f"\\u{int.from_bytes(encoded[k:k + 2], 'big'):04x}" for k in range(0, len(encoded), 2))
        else:
            out.append(c)
    return "".join(out)


def configure(properties, jvm):
    lines = list(properties_lines(properties))
    defaults = {k: v for _, k, v in lines if k is not None}
    values = {}
    values["motd"] = ask("Сообщение в списке серверов", defaults.get("motd", "A Minecraft Server"), preserve_spaces=True)
    values["difficulty"] = choice("Сложность", defaults.get("difficulty", "easy"),
                                  dict(peaceful="мирная", easy="лёгкая", normal="нормальная", hard="сложная"))
    values["white-list"] = choice("Белый список", defaults.get("white-list", "false"),
                                  {"false": "выключен", "true": "включён"})
    if values["white-list"] == "true":
        print("Добавьте игрока из консоли сервера командой whitelist add <ник>.")
    values["max-players"] = integer("Максимум игроков", defaults.get("max-players", "20"), 1)
    print("В офлайн-режиме сервер не проверяет подлинность аккаунта.")
    values["online-mode"] = choice("Проверка аккаунтов", defaults.get("online-mode", "true"),
                                   {"true": "лицензионный", "false": "без онлайн-проверки (офлайн, в том числе для клиентов без лицензии)"})
    values["level-name"] = ask("Имя папки мира", defaults.get("level-name", "world"), validate_world_name, preserve_spaces=True)
    seed = defaults.get("level-seed", "")
    values["level-seed"] = ask("Сид мира", seed, display=seed or "случайный", preserve_spaces=True)
    values["server-port"] = integer("Порт подключения", defaults.get("server-port", "25565"), 1, 65535)
    values["view-distance"] = integer("Дистанция прорисовки в чанках", defaults.get("view-distance", "10"), 3, 32)
    values["simulation-distance"] = integer("Дистанция симуляции в чанках", defaults.get("simulation-distance", "10"), 3, 32)
    heap = heap_options(jvm)
    max_mb = integer("Максимум оперативной памяти Java в МБ", str(heap["x"][1] // 2**20), 1)
    initial, initial_bytes = heap["s"]
    if initial_bytes > int(max_mb) * 2**20:
        initial = f"-Xms{max_mb}M"
    other = TOKEN.sub(lambda m: "" if HEAP.fullmatch(m[0].strip("\"'")) else m[0], jvm)
    jvm = other.rstrip() + ("\n" if other.strip() else "") + f"{initial}\n-Xmx{max_mb}M\n"

    # Replace even duplicate physical entries without leaving an overriding old value.
    missing = dict(values)
    result = []
    for raw, key, _ in lines:
        if key in values:
            if key in missing:
                result.append(f"{key}={escape_value(missing.pop(key))}")
        else:
            result.append(raw)
    result.extend(f"{key}={escape_value(value)}" for key, value in missing.items())
    return "\n".join(result).rstrip("\n") + "\n", jvm
