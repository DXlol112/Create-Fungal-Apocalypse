"""One console command, shared by the Windows and Linux server managers."""
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid


def command(args):
    if len(args) == 1 and args[0] in ("pause", "continue", "cancel", "status"):
        return "cfa pregen " + args[0]
    if (len(args) == 2 and args[0] == "start" and args[1].isascii() and args[1].isdecimal()
            and len(args[1]) <= 8 and 1 <= int(args[1]) <= 29999984):
        return f"cfa pregen start {int(args[1])}"
    raise ValueError("pregen start <радиус в блоках>|pause|continue|cancel|status")


def main(args):
    request = uuid.uuid4().hex
    text = f"{command(args)} {request}"
    marker = f"]: [CFA pregen] {request} ".encode("ascii")
    manager = [sys.executable, "manage.py"] if os.name == "nt" else ["bash", "manage.sh"]
    with Path("logs/latest.log").open("rb") as stream:
        stream.seek(0, 2)
        result = subprocess.run([*manager, "command", text])
        if result.returncode:
            return result.returncode
        deadline = time.monotonic() + 20
        pending = b""
        while time.monotonic() < deadline:
            pending += stream.read()
            while b"\n" in pending:
                line, pending = pending.split(b"\n", 1)
                if marker in line:
                    status = line.split(marker, 1)[1].decode("utf-8", errors="replace").strip()
                    print(status)
                    return int(not status.startswith("OK "))
            time.sleep(0.1)
    raise TimeoutError("Нет подтверждения Chunky. Проверьте logs/latest.log.")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError, ValueError) as error:
        sys.exit(str(error))
