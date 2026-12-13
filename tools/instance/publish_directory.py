"""Publish a verified staging directory at an unused path."""
import ctypes
import errno
import os
import sys
import time


AT_FDCWD = -100
RENAME_NOREPLACE = 1


def _publish_linux(stage, destination):
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise OSError("Для безопасной публикации требуется Linux с поддержкой renameat2")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(AT_FDCWD, os.fsencode(stage), AT_FDCWD, os.fsencode(destination), RENAME_NOREPLACE):
        code = ctypes.get_errno()
        if code == errno.EEXIST:
            raise FileExistsError(f"Каталог назначения уже существует: {destination}")
        raise OSError(code, os.strerror(code), str(destination))


def publish(stage, destination):
    if sys.platform == "linux":
        _publish_linux(stage, destination)
        return
    for attempt in range(10):
        if os.path.lexists(destination):
            raise FileExistsError(f"Каталог назначения уже существует: {destination}")
        try:
            stage.rename(destination)
            return
        except PermissionError:
            if sys.platform != "win32" or attempt == 9:
                raise
            time.sleep(0.5 * (attempt + 1))
