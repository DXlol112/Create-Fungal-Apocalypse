"""Backup worker for the Linux and Windows server managers."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
import uuid
import zipfile

SCRIPT_ROOT = Path(__file__).resolve().parent
if not (SCRIPT_ROOT / "tools/instance/server_world.py").is_file():
    SCRIPT_ROOT = SCRIPT_ROOT.parent
sys.path.insert(0, str(SCRIPT_ROOT))
from tools.instance.server_world import read_world_name

ROOT = Path.cwd()
CONFIG = ROOT / "backup.toml"
FILES = ("config", "defaultconfigs", "kubejs", "tacz", "server.properties", "whitelist.json",
         "ops.json", "banned-ips.json", "banned-players.json", "user_jvm_args.txt", "backup.toml")
KINDS = ("manual", "auto", "start", "stop", "restart", "pre-update", "pre-restore")
PATTERN = re.compile(r"^CFA_(\d{8}T\d{12}Z)_(manual|auto|start|stop|restart|pre-update|pre-restore)_([a-f0-9]{8})\.zip$")


def settings():
    with CONFIG.open("rb") as stream:
        cfg = tomllib.load(stream)
    b = cfg["backup"]
    if (type(b["interval_minutes"]) is not int or b["interval_minutes"] < 1
            or not 0 <= b["compression_level"] <= 9 or cfg["storage"]["min_free_space_gb"] < 0
            or min(cfg["consistency"].values()) <= 0):
        raise ValueError("Недопустимый интервал, тайм-аут, свободное место или уровень сжатия")
    if any(v < 0 for k, v in cfg["retention"].items() if not k.startswith("protect_")):
        raise ValueError("Пределы хранения должны быть неотрицательными")
    return cfg


def world_name():
    name = read_world_name(ROOT, override=os.environ.get("WORLD_DIR"))
    if os.path.normcase(name) in {*FILES, "mods", "tools", "logs", "libraries"}:
        raise ValueError("Каталог мира совпадает со служебным каталогом")
    return name


def owned(directory):
    return sorted(p for p in directory.glob("CFA_*.zip") if PATTERN.fullmatch(p.name) and not p.is_symlink())


def prune(directory, cfg):
    entries = owned(directory)
    total = sum(p.stat().st_size for p in entries)
    keep = cfg["min_backups_to_keep"]
    remaining = len(entries)
    for p in entries[:max(0, len(entries) - keep)]:
        stamp, kind, _ = PATTERN.fullmatch(p.name).groups()
        if kind == "manual" and cfg["protect_manual_backups"]:
            continue
        if kind in ("pre-update", "pre-restore") and cfg["protect_pre_update_backups"]:
            continue
        age = (datetime.now(timezone.utc) - datetime.strptime(stamp, "%Y%m%dT%H%M%S%fZ").replace(tzinfo=timezone.utc)).days
        if ((cfg["max_age_days"] and age >= cfg["max_age_days"]) or
                (cfg["max_backups"] and remaining > cfg["max_backups"]) or
                (cfg["max_total_size_gb"] and total > cfg["max_total_size_gb"] * 1024**3)):
            total -= p.stat().st_size
            remaining -= 1
            p.unlink()
            p.with_suffix(".sha256").unlink(missing_ok=True)
            logging.info("Ротация %s", p.name)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def command(text):
    if sys.platform == "win32":
        from manage import send_command
        return send_command(text)
    mux = os.environ["CFA_TMUX_SOCKET"]
    subprocess.run(["tmux", "-L", mux, "send-keys", "-t", "minecraft:0.0", "-l", text,
                    ";", "send-keys", "-t", "minecraft:0.0", "Enter"], check=True, timeout=10)


def save_watchdog(token, seconds):
    marker = ROOT / ".cfa-save-pause"
    deadline = time.monotonic() + seconds
    while marker.exists() and marker.read_text(encoding="ascii") == token:
        if time.monotonic() >= deadline:
            command("save-on")
            return
        time.sleep(0.25)


@contextmanager
def pause_generation(timeout):
    if os.environ.get("CFA_ONLINE") != "1":
        yield
        return
    hold = ROOT / ".cfa-pregen-hold"
    ready = ROOT / ".cfa-pregen-ready"
    pending = ROOT / ".cfa-pregen-hold.tmp"
    token = f"{os.getpid()} {uuid.uuid4().hex}"
    ready.unlink(missing_ok=True)
    try:
        pending.write_text(token, encoding="ascii")
        pending.replace(hold)
        deadline = time.monotonic() + timeout
        while not ready.is_file() or ready.read_text(encoding="ascii") != token:
            if time.monotonic() >= deadline:
                raise TimeoutError("Сервер не подтвердил паузу Chunky")
            time.sleep(0.2)
        logging.info("Пауза Chunky подтверждена")
        yield
    finally:
        pending.unlink(missing_ok=True)
        hold.unlink(missing_ok=True)
        ready.unlink(missing_ok=True)


@contextmanager
def frozen(cfg):
    if os.environ.get("CFA_ONLINE") != "1":
        yield float("inf")
        return
    log = ROOT / "logs/latest.log"
    with log.open("rb") as stream:
        stream.seek(0, 2)
        deadline = time.monotonic() + cfg["max_save_pause_seconds"]
        marker = ROOT / ".cfa-save-pause"
        token = uuid.uuid4().hex
        marker.write_text(token, encoding="ascii")
        subprocess.Popen([sys.executable, __file__, "--watch-save", token, str(cfg["max_save_pause_seconds"])],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         close_fds=True, start_new_session=os.name == "posix",
                         creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        try:
            started = time.monotonic()
            command("save-off")
            command("save-all flush")
            until = min(deadline, time.monotonic() + cfg["save_timeout_seconds"])
            seen = b""
            while time.monotonic() < until:
                seen = (seen + stream.read())[-131072:]
                if re.search(rb"\]: Saved the game(?:\r?\n|$)", seen):
                    break
                time.sleep(0.2)
            else:
                raise TimeoutError("Сервер не подтвердил save-all flush")
            logging.info("save-all flush: %.2f с", time.monotonic() - started)
            yield deadline
        finally:
            command("save-on")
            marker.unlink(missing_ok=True)


def verify(path, world, sidecar=True):
    if sidecar:
        if path.with_suffix(".sha256").read_text(encoding="ascii").strip() != sha(path):
            raise ValueError("SHA-256 архива не совпадает")
    with zipfile.ZipFile(path) as archive:
        seen = set()
        for entry in archive.infolist():
            name = PurePosixPath(entry.filename)
            if (not name.parts or name.parts[0] not in {world, *FILES} or name.is_absolute() or ".." in name.parts
                    or "\\" in entry.filename or ":" in entry.filename or name in seen
                    or (entry.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError(f"Недопустимый путь в копии: {entry.filename}")
            seen.add(name)
        if PurePosixPath(world, "level.dat") not in seen or archive.testzip() is not None:
            raise ValueError("В архиве отсутствует level.dat или повреждены данные")


def create(cfg, directory, world, kind, *, defer_prune=False):
    with pause_generation(cfg["consistency"]["save_timeout_seconds"]):
        return create_paused(cfg, directory, world, kind, defer_prune=defer_prune)


def create_paused(cfg, directory, world, kind, *, defer_prune=False):
    if not (ROOT / world / "level.dat").is_file():
        raise ValueError(f"Не найден {world}/level.dat")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = directory / f"CFA_{stamp}_{kind}_{uuid.uuid4().hex[:8]}.zip"
    temp = dest.with_suffix(".zip.part")
    checksum = dest.with_suffix(".sha256")
    started = time.monotonic()
    copied = 0
    files = 0
    last_progress = started
    logging.info("Начата копия %s, мир %s", kind, world)
    try:
        # Stage a consistent copy quickly. Compression and verification take place after save-on.
        with tempfile.TemporaryDirectory(prefix=".cfa-stage-", dir=directory) as tmp:
            stage = Path(tmp)
            spark_temp = ROOT / "config/spark/tmp"

            def inventory(names):
                entries = {}
                for name in names:
                    root = ROOT / name
                    if root.is_symlink():
                        raise ValueError(f"Символьная ссылка: {root}")
                    if not root.exists():
                        continue
                    for src in root.rglob("*") if root.is_dir() else [root]:
                        # The live Spark recorder updates its temporary JFR files during save-all.
                        if src.is_relative_to(spark_temp):
                            continue
                        if src.is_symlink():
                            raise ValueError(f"Символьная ссылка: {src}")
                        if src.is_file() and src.name != "session.lock":
                            stat = src.stat()
                            entries[src] = (stat.st_size, stat.st_mtime_ns)
                return entries

            def copy_files(entries, deadline):
                nonlocal copied, files, last_progress
                required = sum(size for size, _ in entries.values())
                reserve = cfg["storage"]["min_free_space_gb"] * 1024**3
                if shutil.disk_usage(directory).free < reserve + required:
                    raise OSError("Недостаточно места для резервной копии")
                for src in entries:
                    dst = stage / src.relative_to(ROOT)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    with src.open("rb") as inp, dst.open("xb") as out:
                        while chunk := inp.read(1024 * 1024):
                            now = time.monotonic()
                            if now >= deadline:
                                raise TimeoutError("Превышено время паузы сохранения")
                            out.write(chunk)
                            copied += len(chunk)
                            if now - last_progress >= 5:
                                logging.info("Скопировано %d файлов, %d байт", files, copied)
                                if shutil.disk_usage(directory).free < reserve:
                                    raise OSError("Недостаточно места для резервной копии")
                                last_progress = now
                    files += 1

            configuration = inventory(FILES)
            copy_files(configuration, float("inf"))
            logging.info("Копирование настроек: %.2f с", time.monotonic() - started)
            with frozen(cfg["consistency"]) as deadline:
                copying = time.monotonic()
                if inventory(FILES) != configuration:
                    raise ValueError("Настройки изменились при копировании. Повторите операцию.")
                copy_files(inventory([world]), deadline)
                if time.monotonic() >= deadline:
                    raise TimeoutError("Превышено время паузы сохранения")
            compressing = time.monotonic()
            logging.info("Копирование мира: %.2f с", compressing - copying)
            with zipfile.ZipFile(temp, "x", zipfile.ZIP_DEFLATED, compresslevel=cfg["backup"]["compression_level"]) as out:
                for f in stage.rglob("*"):
                    if f.is_file():
                        if shutil.disk_usage(directory).free - f.stat().st_size < cfg["storage"]["min_free_space_gb"] * 1024**3:
                            raise OSError("Недостаточно места для архива")
                        out.write(f, f.relative_to(stage))
            logging.info("Сжатие ZIP: %.2f с", time.monotonic() - compressing)
        checking = time.monotonic()
        verify(temp, world, False)
        checksum.write_text(sha(temp) + "\n", encoding="ascii")
        logging.info("Проверка CRC и SHA-256: %.2f с", time.monotonic() - checking)
        temp.replace(dest)
        logging.info("Готова копия %s (%d байт, %d файлов, %.1f с)", dest.name, dest.stat().st_size,
                     files, time.monotonic() - started)
        if not defer_prune:
            prune(directory, cfg["retention"])
        print(dest)
    finally:
        temp.unlink(missing_ok=True)
        if not dest.exists():
            checksum.unlink(missing_ok=True)


def rename_for_restore(source, target):
    for attempt in range(10):
        try:
            source.rename(target)
            return
        except PermissionError:
            if attempt == 9:
                raise
            time.sleep(0.5 * (attempt + 1))


def restore(cfg, directory, world, path):
    if os.environ.get("CFA_ONLINE") == "1":
        raise ValueError("Для восстановления остановите сервер")
    verify(path, world)
    # A restore replaces config (including the validator inventory), but never mods/.
    inventory = "config/cfa/required-mods.json"
    with zipfile.ZipFile(path) as archive:
        if inventory in archive.namelist():
            rows = json.loads(archive.read(inventory))["mods"]
            expected = sorted(row["sha256"] for row in rows if "server" in row["sides"])
            installed = sorted(sha(jar) for jar in (ROOT / "mods").glob("*.jar"))
            if not expected or installed != expected:
                raise ValueError("Моды сервера не совпадают с копией. Восстановите её в сборке исходной версии.")
        elif (ROOT / inventory).exists():
            raise ValueError("В копии нет списка модов CFA. Восстановите её в сборке исходной версии.")
    if (ROOT / world).exists():
        # A pre-restore copy can push the selected source out of the retention window.
        create(cfg, directory, world, "pre-restore", defer_prune=True)
    with tempfile.TemporaryDirectory(prefix=".cfa-restore-", dir=ROOT) as temp:
        stage = Path(temp)
        with zipfile.ZipFile(path) as archive:
            archive.extractall(stage)
        names = [p.name for p in stage.iterdir()]
        old = Path(tempfile.mkdtemp(prefix=".cfa-before-restore-", dir=ROOT))
        moved, installed = [], []
        try:
            for n in names:
                if (ROOT / n).exists():
                    rename_for_restore(ROOT / n, old / n)
                    moved.append(n)
                rename_for_restore(stage / n, ROOT / n)
                installed.append(n)
        except BaseException:
            for n in reversed(installed):
                rename_for_restore(ROOT / n, stage / n)
            for n in reversed(moved):
                rename_for_restore(old / n, ROOT / n)
            old.rmdir()
            raise
        shutil.rmtree(old)
    print("Восстановлено", path.name)
    prune(directory, cfg["retention"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="manual")
    parser.add_argument("archive", nargs="?")
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    action = args.action
    world = world_name()
    if action == "start" and not (ROOT / world / "level.dat").is_file():
        return
    cfg = settings()
    directory = Path(os.environ.get("BACKUP_DIR", cfg["backup"]["directory"])).resolve()
    if directory == ROOT or any(directory.is_relative_to(ROOT / n) for n in (world, *FILES)):
        raise ValueError("Недопустимое расположение каталога резервных копий")
    directory.mkdir(parents=True, exist_ok=True)
    (ROOT / "logs").mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT / "logs/cfa-backup.log", level=logging.INFO, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")
    if action in KINDS:
        if action != "manual" and (not cfg["backup"]["enabled"] or (action in ("start", "stop", "restart")
                and not cfg["backup"]["backup_on_" + action]) or (action == "pre-update" and not cfg["backup"]["backup_before_update"])):
            return
        create(cfg, directory, world, action)
    elif action in ("list", "status"):
        entries = owned(directory)
        if action == "list":
            print("\n".join(p.name for p in entries))
        else:
            print(json.dumps(dict(enabled=cfg["backup"]["enabled"], interval_minutes=cfg["backup"]["interval_minutes"],
                                  directory=str(directory), latest=entries[-1].name if entries else None,
                                  count=len(entries), bytes=sum(p.stat().st_size for p in entries),
                                  free_bytes=shutil.disk_usage(directory).free,
                                  last_error=(ROOT / "logs/cfa-backup-error.txt").read_text(encoding="utf-8")
                                  if (ROOT / "logs/cfa-backup-error.txt").is_file() else None), ensure_ascii=False))
    elif action in ("verify", "restore"):
        if not args.archive or not PATTERN.fullmatch(args.archive):
            raise ValueError("Укажите имя копии из backup list")
        path = directory / args.archive
        if action == "verify":
            verify(path, world)
            print("CRC и SHA-256 OK", path.name)
        else:
            if not args.confirm and input(f"Введите RESTORE для замены {world}: ") != "RESTORE":
                raise ValueError("Восстановление отменено")
            restore(cfg, directory, world, path)
    elif action == "cleanup":
        prune(directory, cfg["retention"])
    elif action in ("enable", "disable"):
        s = CONFIG.read_text(encoding="utf-8")
        updated, count = re.subn(r"(?m)^enabled\s*=\s*(true|false)\s*$",
                                 "enabled = " + ("true" if action == "enable" else "false"), s, count=1)
        if count != 1:
            raise ValueError("Параметр enabled не найден в backup.toml")
        with tempfile.NamedTemporaryFile("w", dir=ROOT, delete=False, encoding="utf-8") as temp:
            temp.write(updated)
        Path(temp.name).replace(CONFIG)
    elif action == "interval":
        backup = cfg["backup"]
        print(backup["interval_minutes"] * 60 if backup["enabled"] else 0)
    elif action != "reload":
        raise ValueError(f"Неизвестная команда: {action}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--watch-save":
        save_watchdog(sys.argv[2], int(sys.argv[3]))
        sys.exit(0)
    def interrupt(signum, frame):
        raise InterruptedError(f"Сигнал {signum}")
    signal.signal(signal.SIGTERM, interrupt)
    try:
        main()
    except Exception as error:
        logging.error("%s", error)
        (ROOT / "logs").mkdir(exist_ok=True)
        (ROOT / "logs/cfa-backup-error.txt").write_text(f"{datetime.now(timezone.utc).isoformat()} {error}\n",
                                                        encoding="utf-8")
        raise SystemExit(str(error))
