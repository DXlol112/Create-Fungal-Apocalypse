"""Windows counterpart of start.sh and shared Java discovery for setup."""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def find_java(version):
    local = Path.home() / ".local/opt/cfa-java17/bin/java"
    requested = os.environ.get("JAVA_BIN") or (str(local) if os.access(local, os.X_OK) else "java")
    java = shutil.which(requested)
    if java:
        java = os.path.abspath(java)
        try:
            result = subprocess.run([java, "-version"], capture_output=True, encoding="utf-8",
                                    errors="replace", timeout=15 if sys.platform == "win32" else None)
        except subprocess.TimeoutExpired:
            raise ValueError(f"Java не ответила. Укажите Java {version} в JAVA_BIN. Проверено: {java}") from None
        if result.returncode == 0 and re.search(rf'version "{version}(?:[.+"]|$)', result.stderr + result.stdout):
            return java
    raise ValueError(f"Установите Java {version} и укажите её в JAVA_BIN. Проверено: {requested}")


def forge_arguments(minecraft, forge):
    filename = "win_args.txt" if sys.platform == "win32" else "unix_args.txt"
    return Path("libraries/net/minecraftforge/forge") / f"{minecraft}-{forge}" / filename


def validate(action, *, live_registry=True):
    if action == "validate":
        args = ["tests.validation.validate_mods", "--instance", ".", "--side", "server"]
    else:
        args = ["tests.validation.validate_quests", "--instance", "."]
        registry = Path("local/cfa-quest-registry.json")
        if live_registry and registry.is_file():
            args.extend(["--registry", registry])
    subprocess.run([sys.executable, "-m", *args], check=True)


def check():
    java = find_java(17)
    forge = Path("forge-version.txt").read_text(encoding="ascii").strip()
    version = Path("minecraft-version.txt")
    minecraft = version.read_text(encoding="ascii").strip() if version.is_file() else "1.20.1"
    args = forge_arguments(minecraft, forge)
    if not args.is_file():
        raise ValueError(f"Установите Forge {forge} в эту папку через installer.jar --installServer.")
    validate("validate")
    validate("validate-quests", live_registry=False)
    return [java, "-Dfile.encoding=UTF-8", "-Dlog4j2.configurationFile=classpath:log4j2.xml,cfa-console.xml",
            "@user_jvm_args.txt", f"@{args.as_posix()}", "nogui"]


@contextmanager
def exclusive(name):
    # No sharing. An inherited handle keeps the lock until Java exits, even if its parent dies.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    create.restype = wintypes.HANDLE
    handle = create(name, 0xC0000000, 0, None, 4, 0x80, None)  # read/write, OPEN_ALWAYS
    if handle == wintypes.HANDLE(-1).value:
        code = ctypes.get_last_error()
        if code == 32:  # ERROR_SHARING_VIOLATION
            raise BlockingIOError("Уже выполняется другая команда управления сервером." if name == ".cfa-manager.lock"
                                  else "Сервер уже запущен другим способом или создаётся резервная копия.")
        raise ctypes.WinError(code)
    try:
        yield handle
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))


def launch(args, **options):
    with exclusive(".cfa-runtime.lock") as handle:
        os.set_handle_inheritable(handle, True)
        startup = subprocess.STARTUPINFO()
        startup.lpAttributeList = {"handle_list": [handle]}
        return subprocess.Popen(args, startupinfo=startup, **options)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    try:
        args = check()
        if sys.argv[1:2] != ["--check"]:
            sys.exit(launch([*args, *sys.argv[1:]]).wait())
    except BlockingIOError as error:
        print(error, file=sys.stderr)
        sys.exit(75)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
