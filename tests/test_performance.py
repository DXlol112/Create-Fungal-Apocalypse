import json
import os
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zipfile

from server import backup, pregen
from tools.release.pack_build import base_inventory, curse_replacements, required_mods, select_additions
from tools.release.upstream import excluded
from tools.validation.registry_snapshot import read


ROOT = Path(__file__).resolve().parents[1]


class PregenerationTests(unittest.TestCase):
    def test_commands(self):
        for action in ("pause", "status", "continue", "cancel"):
            self.assertEqual(pregen.command([action]), "cfa pregen " + action)
        self.assertEqual(pregen.command(["start", "4000"]), "cfa pregen start 4000")
        for args in ([], ["start"], ["stop"], ["pause", "1"], ["start", "0"], ["start", "29999985"],
                     ["start", "-64"], ["start", "4000\nstop"], ["continue\nstop"]):
            with self.subTest(args=args), self.assertRaises(ValueError):
                pregen.command(args)

    def test_hold_released_after_failure_and_old_ack_ignored(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(backup, "ROOT", Path(temp)), \
                patch.dict(os.environ, {"CFA_ONLINE": "1"}):
            hold = Path(temp) / ".cfa-pregen-hold"
            ready = Path(temp) / ".cfa-pregen-ready"
            ready.write_text("stale")

            def acknowledge(_):
                self.assertFalse(ready.exists())
                ready.write_bytes(hold.read_bytes())

            with patch.object(backup.time, "sleep", side_effect=acknowledge) as wait:
                with self.assertRaisesRegex(RuntimeError, "copy failed"):
                    with backup.pause_generation(10):
                        self.assertTrue(hold.is_file())
                        raise RuntimeError("copy failed")
                wait.assert_called_once()
            self.assertFalse(hold.exists())
            self.assertFalse(ready.exists())

    def test_timeout_prevents_save_off(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(backup, "ROOT", Path(temp)), \
                patch.dict(os.environ, {"CFA_ONLINE": "1"}), patch.object(backup, "command") as command:
            with self.assertRaisesRegex(TimeoutError, "Chunky"):
                backup.create({"consistency": {"save_timeout_seconds": 0}}, Path(temp), "world", "manual")
            command.assert_not_called()
            self.assertEqual(list(Path(temp).iterdir()), [])


class PerformancePackTests(unittest.TestCase):
    def test_setup_includes_forge_sources_and_cfa_templates(self):
        listed = (ROOT / "pack/server-setup-files.txt").read_text(encoding="utf-8").splitlines()
        for pattern in ("tools/forge/src/**/*.java", "overrides/defaultconfigs/cfa-*.toml"):
            for path in ROOT.glob(pattern):
                with self.subTest(path=path):
                    self.assertEqual(listed.count(path.relative_to(ROOT).as_posix()), 1)

    def test_horde_defaults_and_embedded_classes(self):
        path = ROOT / "overrides/defaultconfigs/cfa-horde-navigation.toml"
        nav = tomllib.loads(path.read_text(encoding="utf-8"))["navigation"]
        self.assertTrue(nav["enabled"])
        self.assertFalse(nav["asyncFields"])
        self.assertGreater(nav["minimumRequests"], 1)
        with zipfile.ZipFile(ROOT / "overrides/mods/cfa-validator-1.0.0.jar") as archive:
            for name in ("FlowField", "HordeNavigation", "HordeTargetsGoal", "ShipFrames", "CollisionCandidates"):
                archive.getinfo(f"cfa/{name}.class")
            self.assertFalse(any("Bench" in member for member in archive.namelist()))

    def test_spore_replaces_both_sides_and_drops_legacy_tables(self):
        lock = json.loads((ROOT / "pack/files.lock.json").read_text(encoding="utf-8"))
        base = base_inventory(ROOT)
        additions = select_additions(lock)
        inventory = required_mods(ROOT, lock, base, additions, curse_replacements(additions))
        spore, = [entry for entry in inventory["mods"] if "spore" in entry["mod_ids"]]
        self.assertEqual(spore["version"], "2.2.0j")
        self.assertEqual(set(spore["sides"]), {"client", "server"})
        self.assertIn(base[678295]["sha256"], inventory["excluded_hashes"])
        for name in ("sporeconfig", "sporedata", "sporeconfig_old", "sporedata_old"):
            self.assertTrue(excluded(f"config/{name}.toml"))

    def test_combat_defaults_match_live_registry_and_embedded_schema(self):
        registry = read(ROOT / "pack/quest-registry.json.gz")
        config = ROOT / "overrides/defaultconfigs"
        combat = tomllib.loads((config / "cfa-spore-combat.toml").read_text(encoding="utf-8"))
        self.assertFalse(combat["mobs"].keys() - set(registry["entities"]))
        self.assertEqual(combat["mobs"]["spore:howitzer"]["follow_range"], 128)
        self.assertEqual(combat["mobs"]["spore:inf_human"]["follow_range"], 16)
        with zipfile.ZipFile(ROOT / "overrides/mods/cfa-validator-1.0.0.jar") as archive:
            self.assertEqual(json.loads(archive.read("cfa/spore-defaults.json"))["mobs"], combat["mobs"])
            for name in json.loads(archive.read("cfa.spore.mixins.json"))["mixins"]:
                archive.getinfo(f"cfa/mixin/{name}.class")
        recipes = dict(registry["recipes"])
        for name in ("halogen_light", "broken_halogen_light"):
            self.assertEqual(recipes["spore:" + name], "spore:halogen_light")

    def test_cleanup_defaults_keep_protection_and_no_remains_removal(self):
        path = ROOT / "overrides/defaultconfigs/cfa-entity-cleanup.toml"
        settings = tomllib.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(settings["cleanup"]["adaptiveMode"])
        self.assertTrue(settings["cleanup"]["enabled"])
        self.assertGreaterEqual(settings["cleanup"]["emergencyMspt"], 65)
        self.assertGreaterEqual(settings["cleanup"]["minimumIdlePercent"], 30)
        self.assertGreaterEqual(settings["cleanup"]["protectedRadius"], 24)
        self.assertLessEqual(settings["cleanup"]["maxRemovalsPerCheck"], 5)
        self.assertFalse(settings["remains"]["enabled"])
