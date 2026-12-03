"""Read the SNBT syntax emitted by the pinned FTB Quests, including optional commas."""
import re

TOKEN = re.compile(r"""\s+|\#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{}\[\]:,;]|[^\s{}\[\]:,;"'#]+""")
NUMBER = re.compile(r"[-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?[bBsSlLfFdD]?")


def loads(source):
    tokens = []
    end = 0
    for part in TOKEN.finditer(source):
        if part.start() != end:
            raise ValueError(f"Некорректный SNBT около {end}")
        end = part.end()
        if not part[0].isspace() and not part[0].startswith("#"):
            tokens.append(part[0])
    if end != len(source):
        raise ValueError("Незакрытая строка SNBT")
    position = 0

    def take():
        nonlocal position
        if position >= len(tokens):
            raise ValueError("Неожиданный конец SNBT")
        position += 1
        return tokens[position - 1]

    def value(token):
        if token in ("{", "["):
            compound = token == "{"
            closing = "}" if compound else "]"
            result = {} if compound else []
            if not compound and tokens[position:position + 2] in (["I", ";"], ["L", ";"], ["B", ";"]):
                take()
                take()
            while (token := take()) != closing:
                if token == ",":
                    continue
                if compound:
                    key = string(token)
                    if take() != ":" or key in result:
                        raise ValueError(f"Некорректное поле SNBT: {key}")
                    result[key] = value(take())
                else:
                    result.append(value(token))
            return result
        if token in ("}", "]", ":", ";", ","):
            raise ValueError(f"Неожиданный знак: {token}")
        if NUMBER.fullmatch(token):
            number = token.rstrip("bBsSlLfFdD")
            return float(number) if any(c in number.lower() for c in ".e") else int(number)
        if token in ("true", "false"):
            return token == "true"
        return string(token)

    def string(token):
        if token.startswith(('"', "'")):
            return re.sub(r"\\(.)", r"\1", token[1:-1])
        return token

    result = value(take())
    if position != len(tokens):
        raise ValueError("Лишние данные после SNBT")
    return result
