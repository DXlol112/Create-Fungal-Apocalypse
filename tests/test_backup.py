from contextlib import contextmanager, redirect_stdout
import io
from pathlib import Path
import runpy
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]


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
        self.verify = worker["verify"]
        self.config = tomllib.loads((ROOT / "server/backup.toml").read_text(encoding="utf-8"))
        self.config["storage"]["min_free_space_gb"] = 0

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
