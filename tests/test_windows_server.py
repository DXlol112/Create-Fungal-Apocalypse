from contextlib import chdir
from io import BytesIO
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from server import manage, start
from tools.release.build import ROOT, write_setup_zip
from tools.release.pack_build import SERVER_FILES
from tools.release.server_setup import check_tools


class ServerSetupChecks(unittest.TestCase):
    def test_setup_contains_both_launchers_and_cancellation_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            archive = root / "CFA-Server-Setup.zip"
            write_setup_zip(ROOT, archive)
            with zipfile.ZipFile(archive) as bundle:
                for name in {*SERVER_FILES, "manage.sh", "start.sh", "manage.py", "start.py", "manage.bat"}:
                    self.assertIn(f"server/{name}", bundle.namelist())
                bat = bundle.read("server/manage.bat")
                self.assertEqual(bat, b"\r\n".join(bat.splitlines()) + b"\r\n")
            if sys.platform in ("win32", "linux"):
                result = subprocess.run(
                    [sys.executable, "-I", "-X", "utf8", archive, "--output", "server", "--cache", "cache"],
                    cwd=root, input="r\nn\n", capture_output=True, encoding="utf-8", timeout=10,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("minecraft.net/en-us/eula", result.stdout)
                self.assertIn("Установка отменена", result.stderr)
                self.assertEqual(list(root.iterdir()), [archive])

    def test_windows_uses_java_without_unix_tools(self):
        with patch.object(sys, "platform", "win32"), patch("tools.release.server_setup.find_java") as find:
            self.assertIs(check_tools(17), find.return_value)
            find.assert_called_once_with(17)
            self.assertEqual(start.forge_arguments("1.20.1", "47.4.28").name, "win_args.txt")
        with patch.object(sys, "platform", "linux"):
            self.assertEqual(start.forge_arguments("1.20.1", "47.4.28").name, "unix_args.txt")

    def test_scheduler_counts_from_end_of_failed_attempt(self):
        process = Mock()
        clock = 0
        events = []

        def advance(seconds):
            nonlocal clock
            clock += seconds

        def invoke(args):
            events.append((clock, *args[2:]))
            if clock == 3600:
                advance(120)
                return subprocess.CompletedProcess(args, 1)
            return subprocess.CompletedProcess(args, 0)

        process.poll.side_effect = lambda: None if clock <= 7320 else 0
        with patch.object(manage.time, "monotonic", lambda: clock), patch.object(manage.time, "sleep", advance), \
                patch.object(manage.subprocess, "run", invoke):
            manage.schedule(process, lambda: {"backup": {"enabled": True, "interval_minutes": 60}})
        self.assertEqual(events, [
            (3540, "command", manage.NOTICE), (3600, "backup", "auto"),
            (7260, "command", manage.NOTICE), (7320, "backup", "auto"),
        ])

    def test_log_tail_skips_old_data_and_preserves_partial_last_line(self):
        prefix = b"old\n" * 250000
        lines = ("строка" * 50 + "\r\n").encode() * 99 + "конец".encode()
        stream = BytesIO(prefix + lines)
        with patch.object(stream, "read", wraps=stream.read) as read:
            self.assertEqual(manage.log_tail(stream, len(prefix) + len(lines)), lines)
            self.assertLess(sum(call.args[0] for call in read.call_args_list), len(prefix))

    def test_log_follow_waits_for_creation_and_reopens_after_rotation(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(manage.time, "sleep"):
            path = Path(temp) / "latest.log"
            updates = manage.log_updates(path)
            self.assertEqual(next(updates), "")
            lines = [f"строка {i}\n" for i in range(110)]
            path.write_text("".join(lines), encoding="utf-8")
            self.assertEqual(next(updates), "".join(lines[-100:]))
            with path.open("a", encoding="utf-8") as log:
                log.write("новая строка\n")
            self.assertEqual(next(updates), "новая строка\n")
            path.rename(path.with_suffix(".old"))
            path.write_text("повторный запуск\n", encoding="utf-8")
            self.assertEqual(next(updates), "повторный запуск\n")


@unittest.skipUnless(sys.platform == "win32", "Requires Windows file handles")
class WindowsServerChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Сервер CFA"
        self.root.mkdir()
        for name in SERVER_FILES:
            shutil.copyfile(ROOT / "server" / name, self.root / name)
        for name in ("tools/__init__.py", "tools/instance/__init__.py", "tools/instance/server_world.py"):
            (self.root / name).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, self.root / name)
        config = self.root / "backup.toml"
        config.write_text(config.read_text().replace("min_free_space_gb = 5", "min_free_space_gb = 0"))

    def manage(self, *args, code=0, answer=""):
        result = subprocess.run([sys.executable, self.root / "manage.py", *args], cwd=self.root.parent,
                                input=answer, env={**os.environ, "PYTHONUTF8": "1", "WORLD_DIR": "Мир 1",
                                                   "BACKUP_DIR": "backups"},
                                encoding="utf-8", capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stderr or result.stdout)
        return result.stdout.strip()

    def test_batch_forwards_quoted_arguments_and_exit_code_from_another_directory(self):
        (self.root / "manage.py").write_text(
            "import sys\nprint(ascii(sys.argv[1:]))\nsys.exit(17)\n", encoding="ascii",
        )
        args = ["command", "say", "Привет, мир!"]
        result = subprocess.run([self.root / "manage.bat", *args], cwd=self.root.parent,
                                capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 17, result.stderr)
        self.assertEqual(result.stdout.strip(), ascii(args).encode("ascii"))

    def test_batch_rejects_unusable_python(self):
        shutil.copyfile(Path(os.environ["SystemRoot"]) / "System32/where.exe", self.root / "python.exe")
        result = subprocess.run([self.root / "manage.bat", "help"], cwd=self.root,
                                env={**os.environ, "PATH": str(self.root)}, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"Python 3.11+", result.stderr)

    def test_offline_backup_verify_and_restore(self):
        level = self.root / "Мир 1/level.dat"
        level.parent.mkdir()
        level.write_bytes(b"before")
        self.manage("backup")
        archive = self.manage("backup", "list")
        self.assertIn("CRC", self.manage("backup", "verify", archive))
        level.write_bytes(b"after")
        self.manage("backup", "restore", archive, answer="RESTORE\n")
        self.assertEqual(level.read_bytes(), b"before")
        self.assertIn("_pre-restore_", self.manage("backup", "list"))

    def test_server_and_manager_exclusion(self):
        with start.exclusive(str(self.root / ".cfa-manager.lock")):
            self.manage("backup", "status", code=1)
        with start.exclusive(str(self.root / ".cfa-runtime.lock")):
            self.manage("backup", "status", code=1)
        self.manage("backup", "status")
        self.manage("command", "list\nstop", code=2)
        self.manage("command", "list", code=1)

    def test_runtime_lock_is_held_by_child_until_exit(self):
        with chdir(self.root):
            with start.launch([sys.executable, "-c", "input()"], stdin=subprocess.PIPE) as child:
                with self.assertRaises(BlockingIOError), start.exclusive(".cfa-runtime.lock"):
                    pass
                child.communicate(b"\n", timeout=10)
            with start.exclusive(".cfa-runtime.lock"):
                self.assertEqual(child.returncode, 0)
