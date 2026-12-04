"""Write the public installer using the reviewed list of paths."""

import json
import zipfile
from pathlib import PurePosixPath


def write_setup(root, destination):
    listed = (root / "pack/server-setup-files.txt").read_text(encoding="utf-8").splitlines()
    if len(listed) != len(set(listed)) or "tools/server_setup.py" not in listed:
        raise ValueError("Некорректный список файлов установщика")
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(listed):
            path = PurePosixPath(name)
            source = root / path
            if (path.is_absolute() or ".." in path.parts or path.as_posix() != name
                    or not source.resolve().is_relative_to(root) or not source.is_file()):
                raise ValueError(f"Недопустимый файл установщика: {name}")
            data = source.read_bytes()
            if name in ("overrides/kubejs/assets/cfa/lang/en_us.json", "overrides/kubejs/assets/cfa/lang/ru_ru.json"):
                authored = {key: value for key, value in json.loads(data).items()
                            if not key.startswith("cfa.archive.")}
                data = (json.dumps(authored, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            elif source.suffix == ".sh":
                data = data.replace(b"\r\n", b"\n")
            member = "__main__.py" if name == "tools/server_setup.py" else name
            entry = zipfile.ZipInfo(member)
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(destination) as archive:
        if corrupt := archive.testzip():
            raise ValueError(f"Повреждён файл в ZIP: {corrupt}")
