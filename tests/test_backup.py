from contextlib import contextmanager, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("bash") and shutil.which("sha256sum"), "Requires Bash and sha256sum")
class BackupSchedulerChecks(unittest.TestCase):
    def run_scheduler(self, interval):
        with tempfile.TemporaryDirectory() as test_directory:
            shell_setup = Path(test_directory) / "scheduler.sh"
            shell_setup.write_text("""\
unset SECONDS
SECONDS=0
tmux() { (( SECONDS <= 7320 )); }
python3() { printf '%s\\n' "$TEST_BACKUP_INTERVAL"; }
bash() {
  printf '%s %s\\n' "$SECONDS" "$*"
  if (( SECONDS == 3600 )); then
    SECONDS=3720
    return 1
  fi
}
sleep() {
  case $SECONDS in
    0) SECONDS=3530 ;;
    3540) SECONDS=3590 ;;
    3610|3730) SECONDS=7250 ;;
    7260) SECONDS=7310 ;;
    *) SECONDS=$((SECONDS + $1)) ;;
  esac
}
""", encoding="utf-8", newline="\n")
            result = subprocess.run(
                ["bash", (ROOT / "server/manage.sh").as_posix(), "--backup-scheduler"],
                env={**os.environ, "BASH_ENV": shell_setup.as_posix(), "TEST_BACKUP_INTERVAL": str(interval)},
                capture_output=True, encoding="utf-8", timeout=15, check=True,
            )

        return result.stdout.splitlines()

    def test_failed_attempt_waits_an_hour_from_completion(self):
        notice = "manage.sh command say Автоматический бэкап начнётся через 1 минуту."
        self.assertEqual(self.run_scheduler(3600), [
            f"3540 {notice}",
            "3600 manage.sh backup auto",
            f"7260 {notice}",
            "7320 manage.sh backup auto",
        ])

    def test_disabled_scheduler_skips_notice_and_backup(self):
        self.assertEqual(self.run_scheduler(0), [])


class OnlineBackupChecks(unittest.TestCase):
    def setUp(self):
        test_directory = tempfile.TemporaryDirectory()
        self.addCleanup(test_directory.cleanup)
        self.root = Path(test_directory.name)
        self.backups = self.root / "backups"
        self.backups.mkdir()
        world = self.root / "world"
        world.mkdir()
        (world / "level.dat").write_bytes(b"world fixture")
        self.recording = self.root / "config/spark/tmp/spark-live-profile-data.jfr.tmp"
        self.recording.parent.mkdir(parents=True)
        self.recording.write_bytes(b"recording started")
        self.spark_config = self.root / "config/spark/config.json"
        self.spark_config.write_text("{}", encoding="utf-8")
        worker = runpy.run_path(str(ROOT / "server/backup.py"))
        self.create = worker["create"]
        self.restore = worker["restore"]
        self.prune = worker["prune"]
        self.verify = worker["verify"]
        self.config = tomllib.loads((ROOT / "server/backup.toml").read_text(encoding="utf-8"))
        self.config["storage"]["min_free_space_gb"] = 0

    def test_retention_counts_all_kinds_without_expiring_old_archives(self):
        self.assertEqual(self.config["backup"]["interval_minutes"], 120)
        retention = self.config["retention"]
        archives = []
        for day in range(1, 29):
            kind = ("auto", "manual", "pre-update", "pre-restore")[day % 4]
            path = self.backups / f"CFA_200001{day:02d}T000000000000Z_{kind}_01234567.zip"
            path.touch()
            path.with_suffix(".sha256").touch()
            archives.append(path)
        unrelated = self.backups / "other.zip"
        unrelated.touch()
        self.prune(self.backups, retention)
        self.assertEqual(sorted(self.backups.glob("CFA_*.zip")), archives[-25:])
        self.assertEqual(len(list(self.backups.glob("*.sha256"))), 25)
        retention["max_backups"] = 2
        self.prune(self.backups, retention)
        self.assertEqual(sorted(self.backups.glob("CFA_*.zip")), archives[-2:])
        self.assertTrue(unrelated.exists())

    def test_restore_with_one_slot_keeps_source_until_restore_finishes(self):
        self.config["retention"]["max_backups"] = 1
        level = self.root / "world/level.dat"
        with patch.dict(self.create.__globals__, {"ROOT": self.root}), redirect_stdout(io.StringIO()):
            self.create(self.config, self.backups, "world", "manual")
            source, = self.backups.glob("*.zip")
            level.write_bytes(b"before restore")
            self.restore(self.config, self.backups, "world", source)
        self.assertEqual(level.read_bytes(), b"world fixture")
        remaining, = self.backups.glob("*.zip")
        self.assertIn("_pre-restore_", remaining.name)
        with zipfile.ZipFile(remaining) as backup:
            self.assertEqual(backup.read("world/level.dat"), b"before restore")

    def test_restore_checks_server_jars_before_replacing_config_or_world(self):
        inventory = self.root / "config/cfa/required-mods.json"
        inventory.parent.mkdir()
        jar = self.root / "mods/example.jar"
        jar.parent.mkdir()
        level = self.root / "world/level.dat"
        rows = [{"sides": ["server"], "sha256": hashlib.sha256(b"v1").hexdigest()},
                {"sides": ["client"], "sha256": "0" * 64}]
        inventory.write_text(json.dumps({"mods": rows}), encoding="utf-8")
        with patch.dict(self.create.__globals__, {"ROOT": self.root}), redirect_stdout(io.StringIO()):
            self.create(self.config, self.backups, "world", "manual")
            source, = self.backups.glob("*.zip")
            jar.write_bytes(b"v2")
            inventory.write_bytes(b"current")
            level.write_bytes(b"new world")
            with self.assertRaisesRegex(ValueError, "Моды сервера"):
                self.restore(self.config, self.backups, "world", source)
            self.assertEqual(list(self.backups.glob("*.zip")), [source])
            self.assertEqual(inventory.read_bytes(), b"current")
            self.assertEqual(level.read_bytes(), b"new world")
            jar.write_bytes(b"v1")
            self.restore(self.config, self.backups, "world", source)
            self.assertEqual(level.read_bytes(), b"world fixture")

    def copy_while_changing(self, path):
        @contextmanager
        def pause_save(config):
            path.write_bytes(b"changed while saving")
            yield float("inf")

        with patch.dict(self.create.__globals__, {"ROOT": self.root, "frozen": pause_save}):
            with redirect_stdout(io.StringIO()):
                self.create(self.config, self.backups, "world", "manual")

    def test_spark_recording_is_excluded(self):
        self.copy_while_changing(self.recording)
        archive, = self.backups.glob("*.zip")
        self.verify(archive, "world")
        with zipfile.ZipFile(archive) as backup:
            self.assertEqual(set(backup.namelist()), {"config/spark/config.json", "world/level.dat"})

    def test_real_config_change_prevents_publication(self):
        with self.assertRaisesRegex(ValueError, "Настройки изменились"):
            self.copy_while_changing(self.spark_config)
        self.assertEqual(list(self.backups.iterdir()), [])
