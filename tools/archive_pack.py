"""Write the full profile archives and the standalone server installer."""
import hashlib
import json
import logging
from pathlib import PurePosixPath
import sys
import time
import zipfile


def archive(root, dest, required, settings):
    files = sorted(p for p in root.rglob("*") if p.is_file())
    total = sum(p.stat().st_size for p in files)
    size = 0
    milestone = 10
    start = last = time.monotonic()
    cadence = settings["logging"]["progress_refresh_seconds" if sys.stdout.isatty()
                                  else "non_interactive_log_interval_seconds"]
    part = dest.with_suffix(".zip.part")
    level = settings["archive"]["compression_level"]
    if not 0 <= level <= 9 or cadence <= 0:
        raise ValueError("Недопустимый уровень сжатия или интервал журнала")
    logging.info("%s: 0%%, %d файлов, %d байт", dest.name, len(files), total)
    try:
        with zipfile.ZipFile(part, "x", zipfile.ZIP_DEFLATED, compresslevel=level) as out:
            for index, file in enumerate(files, 1):
                name = file.relative_to(root).as_posix()
                info = zipfile.ZipInfo(name)
                info.compress_type = (zipfile.ZIP_STORED if file.suffix.lower() in {".jar", ".zip", ".png", ".jpg"}
                                      or level == 0 else zipfile.ZIP_DEFLATED)
                info._compresslevel = level
                info.external_attr = (0o100755 if file.suffix == ".sh" else 0o100644) << 16
                with file.open("rb") as src, out.open(info, "w", force_zip64=True) as dst:
                    while chunk := src.read(1024 * 1024):
                        dst.write(chunk)
                        size += len(chunk)
                        now = time.monotonic()
                        percent = 100 * size / total
                        if now - last >= cadence or percent >= milestone:
                            speed = size / max(now - start, .001)
                            logging.info("%s: %.1f%% (%d/%d), %d/%d, %.1f MiB/s, ETA %.1fs, %s", dest.name,
                                         min(99.9, percent), size, total, index, len(files), speed / 2**20,
                                         (total - size) / speed, name)
                            milestone = 10 * (int(percent) // 10 + 1)
                            last = now
        with zipfile.ZipFile(part) as check:
            if required - set(check.namelist()) or check.testzip() is not None:
                raise ValueError(f"Ошибка проверки {dest.name}")
        with part.open("rb") as stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        part.replace(dest)
        logging.info("%s: 100%%, CRC OK, %d байт, %.1f с, SHA-256 %s",
                     dest.name, dest.stat().st_size, time.monotonic() - start, checksum)
        return checksum
    finally:
        part.unlink(missing_ok=True)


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
