import copy
from graphlib import CycleError
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from quest_snbt import loads
from registry_snapshot import fingerprint, read
from validate_mods import validate
from validate_quests import check, read_book


class RegistryFingerprintChecks(unittest.TestCase):
    def test_tacz_fingerprint_uses_contents(self):
        with tempfile.TemporaryDirectory() as temp:
            instance = Path(temp)
            archive = instance / "tacz/pack.zip"
            archive.parent.mkdir()
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_STORED) as pack:
                pack.writestr("a.json", "{}")
                pack.writestr("pack.mcmeta", "{}")
            original = fingerprint(instance)

            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as pack:
                pack.writestr("pack.mcmeta", "{}")
                pack.writestr("a.json", "{}")
            self.assertEqual(fingerprint(instance), original)

            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as pack:
                pack.writestr("pack.mcmeta", "{}")
                pack.writestr("a.json", '{"changed": true}')
            self.assertNotEqual(fingerprint(instance), original)


class QuestChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = read_book(ROOT / "overrides")
        cls.registry = read(ROOT / "pack/quest-registry.json.gz")

    def rejects(self, change):
        book = copy.deepcopy(self.book)
        change(book)
        with patch("validate_quests.read_book", return_value=book), self.assertRaises((ValueError, CycleError)):
            check(ROOT / "overrides", self.registry)

    def test_published_book(self):
        report = check(ROOT / "overrides", self.registry)
        self.assertEqual(report["quests"], 303)
        self.assertTrue(report["registry_checked"])

    def test_missing_and_placeholder(self):
        for bad in ["missing:thing", "ftbquests:missing_item", "minecraft:air", "#cfa:empty"]:
            with self.subTest(bad=bad):
                self.rejects(lambda b: b["cfa_start"]["quests"][0]["tasks"][0].update(item=bad))

    def test_invalid_ftb_signed_id(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0].update(id="CFAD010000000001"))

    def test_duplicate(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0].update(id=b["cfa_start"]["id"]))

    def test_missing_dependency(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0].update(dependencies=["1111111111111111"]))

    def test_cycle(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0].update(dependencies=[b["cfa_start"]["quests"][0]["id"]]))

    def test_final(self):
        self.rejects(lambda b: next(q for q in b["cfa_start"]["quests"] if q["subtitle"].endswith("final}")).update(dependencies=[]))

    def test_wrong_side_gate(self):
        self.rejects(lambda b: b["cfa_medicine"]["quests"][0].update(dependencies=[]))

    def test_negative_reward(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0]["rewards"][0].update(xp=-1))

    def test_checkmark_for_practical(self):
        self.rejects(lambda b: b["cfa_start"]["quests"][0]["tasks"][0].update(type="checkmark"))

    def test_broken_snbt(self):
        with self.assertRaises(ValueError):
            loads('{tasks:[{id:"unterminated')


class ModChecks(unittest.TestCase):
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            mods = root / "mods"
            mods.mkdir()
            jar = mods / "renamed.jar"
            with zipfile.ZipFile(jar, "w") as archive:
                archive.writestr("payload", "example")
            data = jar.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            manifest = {"mods": [{"filename": "official.jar", "sha256": digest, "sides": ["server"]}],
                        "excluded_hashes": []}
            self.assertEqual(validate(root, "server", manifest), [])
            duplicate = mods / "duplicate.jar"
            duplicate.write_bytes(data)
            self.assertTrue(validate(root, "server", manifest))
            duplicate.unlink()
            jar.write_bytes(b"corrupt")
            self.assertTrue(validate(root, "server", manifest))
            jar.unlink()
            self.assertTrue(validate(root, "server", manifest))


if __name__ == "__main__":
    unittest.main()
