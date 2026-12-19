"""Windows counterpart of manage.sh. Run from an installed server."""
import ctypes
from multiprocessing.connection import Client, Listener
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import uuid

if __package__:
    from .start import check, exclusive, launch, validate
else:
    from start import check, exclusive, launch, validate


HELP = """Использование: .\\manage.bat <команда>

  start               Запустить сервер в фоне
  stop                Сохранить мир и остановить сервер
  restart             Остановить и запустить сервер заново
  status              Показать состояние запуска
  console             Открыть консоль Minecraft (выход: Ctrl+C)
  command <команда>   Выполнить одну команду в консоли Minecraft
  pregen start <радиус>|pause|continue|status|cancel
  logs                Следить за logs/latest.log (выход: Ctrl+C)
  validate            Проверить обязательные моды
  validate-quests     Проверить книгу заданий
  backup              Сделать проверенную резервную копию
  backup list|status|enable|disable|reload|cleanup|logs
  backup verify|restore <имя ZIP>
  backup pre-update    Сделать копию перед обновлением
  help                Показать эту справку"""
SESSION = Path(".cfa-session")
CONSOLE = Path("logs/cfa-console.log")
PIPE = "\\\\.\\pipe\\cfa-"
NOTICE = "say Автоматический бэкап начнётся через 1 минуту."


def request(command=""):
    # A fresh local pipe per launch. Only exchange bytes, never deserialize objects.
    token = uuid.UUID(hex=SESSION.read_text(encoding="ascii")).hex
    with Client(PIPE + token, family="AF_PIPE") as connection:
        connection.send_bytes(command.encode("utf-8") + b"\n")
        if not connection.poll(10) or connection.recv_bytes() != b"OK":
            raise TimeoutError("Консоль сервера не ответила.")


def running():
    try:
        request()
        return True
    except (FileNotFoundError, BrokenPipeError, EOFError):
        return False


def send_command(text):
    if not text.strip() or re.search(r"[\x00-\x1f\x7f]", text):
        raise ValueError("Передайте одну строку команды Minecraft.")
    try:
        request(text)
    except (FileNotFoundError, BrokenPipeError, EOFError):
        raise OSError("Сервер выключен.") from None


def serve_commands(listener, process):
    while process.poll() is None:
        try:
            with listener.accept() as connection:
                if not connection.poll(10):
                    continue
                line = connection.recv_bytes(131072)
                if line != b"\n":
                    process.stdin.write(line)
                    process.stdin.flush()
                connection.send_bytes(b"OK")
        except (OSError, EOFError):
            continue


def schedule(process, settings):
    last = time.monotonic()
    announced = 0
    while process.poll() is None:
        try:
            config = settings()["backup"]
            interval = config["interval_minutes"] * 60 if config["enabled"] else 0
            now = time.monotonic()
            if not interval or now - last < interval - 60:
                announced = 0
            elif announced != interval:
                if subprocess.run([sys.executable, "manage.py", "command", NOTICE]).returncode == 0:
                    announced_at = time.monotonic()
                    announced = interval
            elif now - announced_at >= 60:
                subprocess.run([sys.executable, "manage.py", "backup", "auto"])
                last = time.monotonic()
                announced = 0
        except (OSError, KeyError, TypeError, ValueError) as error:
            print(error, file=sys.stderr)
            announced = 0
        time.sleep(10)


def session(args):
    from backup import settings

    token = uuid.uuid4().hex
    with Listener(PIPE + token, family="AF_PIPE") as listener:
        # With stdout redirected, Forge otherwise suppresses the console palette.
        args.insert(1, "-Dterminal.ansi=true")
        with launch(args, stdin=subprocess.PIPE, stdout=sys.stdout, stderr=subprocess.STDOUT) as process:
            threading.Thread(target=serve_commands, args=(listener, process), daemon=True).start()
            pending = SESSION.with_suffix(".tmp")
            pending.write_text(token, encoding="ascii")
            pending.replace(SESSION)
            try:
                threading.Thread(target=schedule, args=(process, settings), daemon=True).start()
                return process.wait()
            finally:
                SESSION.unlink(missing_ok=True)


def backup(args):
    online = running()
    if not online and args[:1] == ["auto"]:
        return
    env = {**os.environ, "CFA_ONLINE": "1" if online else "0"}
    worker = [sys.executable, "backup.py", *args]
    if online:
        subprocess.run(worker, env=env, check=True)
    else:
        with exclusive(".cfa-runtime.lock"):
            subprocess.run(worker, env=env, check=True)


def start_server():
    if running():
        print("Сервер уже запущен.")
        return
    args = check()
    eula = Path("eula.txt")
    if not eula.is_file() or not re.search(r"(?m)^\s*eula\s*=\s*true\s*$", eula.read_text(encoding="utf-8")):
        raise ValueError("Прочитайте Minecraft EULA и подтвердите её в eula.txt перед запуском.")
    backup(["start"])
    CONSOLE.parent.mkdir(exist_ok=True)
    with CONSOLE.open("wb") as stream:
        worker = subprocess.Popen([sys.executable, "-X", "utf8", "manage.py", "--session", *args],
                                  stdin=subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
    deadline = time.monotonic() + 15
    while worker.poll() is None and time.monotonic() < deadline:
        if running():
            print("Запуск начат. Сообщение Done появится в журналах после загрузки мира.")
            return
        time.sleep(0.1)
    raise ValueError(f"Не удалось подтвердить запуск. Проверьте {CONSOLE}.")


def stop_server(kind):
    if not running():
        print("Сервер выключен.")
        return
    timeout = os.environ.get("CFA_STOP_TIMEOUT") or "180"
    if not re.fullmatch(r"[1-9][0-9]{0,3}", timeout):
        print("CFA_STOP_TIMEOUT должен быть числом от 1 до 9999 секунд.", file=sys.stderr)
        sys.exit(2)
    send_command("stop")
    deadline = time.monotonic() + int(timeout)
    while running():
        if time.monotonic() >= deadline:
            raise TimeoutError("Сервер всё ещё останавливается. Проверьте консоль или журнал.")
        time.sleep(1)
    print("Сервер остановлен.", flush=True)
    backup([kind])


def log_tail(stream, size):
    blocks = []
    newlines = 0
    # One extra newline covers a partial first block and a trailing newline.
    while size and newlines <= 100:
        length = min(size, 16384)
        size -= length
        stream.seek(size)
        block = stream.read(length)
        blocks.append(block)
        newlines += block.count(b"\n")
    lines = b"".join(reversed(blocks)).splitlines(keepends=True)
    return b"".join(lines[-100:])


def log_updates(path):
    # Reopen between reads so Forge can rotate the file on Windows.
    position = 0
    identity = None
    while True:
        try:
            with path.open("rb") as stream:
                stat = os.fstat(stream.fileno())
                if identity is None:
                    data = log_tail(stream, stat.st_size)
                    position = stat.st_size
                else:
                    if identity == stat.st_ino and position <= stat.st_size:
                        stream.seek(position)
                    data = stream.read()
                    position = stream.tell()
                identity = stat.st_ino
            yield data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        except FileNotFoundError:
            yield ""
        time.sleep(0.25)


def follow(updates):
    for data in updates:
        if data:
            print(data, end="", flush=True)


def console():
    if not running():
        raise ValueError("Сервер выключен.")
    import msvcrt

    kernel = ctypes.windll.kernel32
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(sys.stdout.fileno()))
    mode = ctypes.c_ulong()
    terminal = kernel.GetConsoleMode(handle, ctypes.byref(mode))
    if terminal:
        kernel.SetConsoleMode(handle, mode.value | 4)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    try:
        updates = log_updates(CONSOLE)
        print(next(updates), end="", flush=True)
        threading.Thread(target=follow, args=(updates,), daemon=True).start()
        for line in sys.stdin:
            if line.strip():
                send_command(line.rstrip("\r\n"))
    finally:
        if terminal:
            kernel.SetConsoleMode(handle, mode.value)


def main(argv):
    action, *args = argv or ["help"]
    if action in ("help", "--help", "-h"):
        print(HELP)
        return
    if action == "--session":
        return session(args)
    if action == "pregen":
        return subprocess.call([sys.executable, "pregen.py", *args])
    simple = ("start", "stop", "restart", "status", "console", "logs", "validate", "validate-quests")
    if action not in ("backup", "command") and (args or action not in simple):
        print(HELP, file=sys.stderr)
        return 2
    if action in ("validate", "validate-quests"):
        return validate(action)
    if action == "logs" or action == "backup" and args[:1] == ["logs"]:
        path = Path("logs/latest.log" if action == "logs" else "logs/cfa-backup.log")
        return follow(log_updates(path))
    if action == "console":
        return console()
    if action == "status":
        subprocess.run([sys.executable, "backup.py", "status"], check=True)
        if not running():
            print("Сессия сервера отсутствует.")
            return 1
        print("Планировщик работает.\nСервер запущен. Готовность к входу показана в журналах.")
        return
    with exclusive(".cfa-manager.lock"):
        if action == "command":
            try:
                send_command(" ".join(args))
            except ValueError as error:
                print(error, file=sys.stderr)
                return 2
        elif action == "backup":
            backup(args)
        else:
            if action in ("stop", "restart"):
                stop_server(action)
            if action in ("start", "restart"):
                start_server()


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (ValueError, OSError) as error:
        sys.exit(str(error))
