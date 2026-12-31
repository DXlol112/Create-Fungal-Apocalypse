import copy
from graphlib import CycleError
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(ROOT))

from tests.validation import validate_quests
from tests.validation.validate_mods import validate
from tests.validation.validate_quests import check, read_book
from tools.forge.build_guard import publish_files
from tools.instance.client_options import read_options
from tools.instance.publish_directory import publish
from tools.instance.server_world import configure_servercore, properties_lines, read_world_name
from tools.instance.update_instance import migrate_quest_data, upgrade
from tools.release.build import assemble_client, verify_manifest, write_setup_zip
from tools.release.pack_build import (
    base_inventory, configure_server_mods, curse_replacements, prepare_validation, select_additions,
)
from tools.release.server_questions import escape_value, heap_options
from tools.release.upstream import excluded
from tools.validation.quest_snbt import loads
from tools.validation.registry_snapshot import fingerprint, read


class ClientReleaseChecks(unittest.TestCase):
    def test_client_is_built_from_curated_overrides(self):
        lock = json.loads((ROOT / "pack/files.lock.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp:
            overrides = assemble_client(Path(temp), lock, [], None, None)
            self.assertTrue((overrides / "config/ftbquests/quests/chapters/cfa_start.snbt").is_file())
            self.assertTrue((overrides / "shaderpacks/Insanity-Shader-Universal-v1.650.zip.txt").is_file())
            self.assertTrue((overrides / "shaderpacks/Hysteria-Shader-RemainsOfChaos-Edition-v1.0.0.zip.txt").is_file())
            for mod in ("create_quarry", "ftbchunks", "ftbfiltersystem", "ftblibrary", "ftbquests", "ftbteams", "vfl"):
                patch = overrides / f"kubejs/assets/{mod}/lang/ru_ru.json"
                self.assertTrue(json.loads(patch.read_text(encoding="utf-8")))
            self.assertFalse((overrides / "config/paxi/datapacks/ImmersiveBunkerItems.zip").exists())
            self.assertFalse((overrides / "config/paxi/datapacks/TBMG.jar").exists())
            bcc = tomllib.loads((overrides / "config/bcc-common.toml").read_text(encoding="utf-8"))
            self.assertEqual(bcc["general"]["modpackVersion"], lock["version"])
            spore = tomllib.loads((overrides / "config/sporeconfig.toml").read_text(encoding="utf-8"))
            self.assertEqual(spore["Global Variables"]["Global Damage Modifier"], 0.8)
            medium = {
                "renderDistance": "8", "simulationDistance": "6", "graphicsMode": "1",
                "renderClouds": '"fast"', "particles": "1", "entityDistanceScaling": "1.0",
                "entityShadows": "false", "mipmapLevels": "4",
            }
            options = read_options(overrides / "options.txt")
            self.assertEqual({key: options[key] for key in medium}, medium)
            self.assertEqual(json.loads(options["resourcePacks"]),
                             ["vanilla", "mod_resources", "file/FreshAnimations_v1.10.4.zip"])
            config = overrides / "config"
            lights = tomllib.loads((config / "sodiumdynamiclights-client.toml").read_text(encoding="utf-8"))
            self.assertEqual(lights["sodiumdynamiclights"]["mode"], "FAST")
            xenon = tomllib.loads((config / "xenon++.toml").read_text(encoding="utf-8"))
            self.assertEqual(xenon["xenonextras"]["general"]["fpsDisplay"], "OFF")
            whitelist = xenon["xenonextras"]["performance"]["distanceCulling"]["tileEntities"]["whitelist"]
            self.assertEqual(whitelist, ["waterframes:*"])
            assets = overrides / "kubejs/assets"
            guide = assets / "appliedcreate/ae2guide"
            for language in ("", "_ru_ru"):
                index = guide / language / "ae2guide/index.md"
                self.assertIn("parent: appliedcreate:index.md", index.read_text(encoding="utf-8"))
            fluid = json.loads((assets / "createpropulsion/blockstates/oxidizer.json").read_text(encoding="utf-8"))
            self.assertEqual(fluid["variants"][""]["model"], "minecraft:block/water")
            self.assertIn("enableShaders=false", (config / "oculus.properties").read_text(encoding="utf-8").splitlines())

    def test_gameplay_files_shipped_in_both_profiles(self):
        release_files = (ROOT / "pack/server-setup-files.txt").read_text(encoding="utf-8").splitlines()
        kit = "overrides/config/starterkit/kits/Kit_1.txt"
        self.assertIn(kit, release_files)
        populated_slots = [line for line in (ROOT / kit).read_text(encoding="utf-8").splitlines()
                           if not line.endswith(" : '',")]
        self.assertEqual(populated_slots, ['0 : \'{Count:1b,id:"ftbquests:book"}\','])
        spawn_file = "overrides/config/incontrol/spawn.json"
        self.assertIn(spawn_file, release_files)
        self.assertEqual(json.loads((ROOT / spawn_file).read_text(encoding="utf-8")),
                         [{"mob": "minecraft:zombie", "mincount": 10, "result": "deny"}])
        ysns = "overrides/config/ysns/disabled_entities.json5"
        self.assertIn(ysns, release_files)
        disabled = json.loads((ROOT / ysns).read_text(encoding="utf-8"))["disabled"]
        self.assertEqual(disabled, ["minecraft:zombie"])

        items = set(read(ROOT / "pack/quest-registry.json.gz")["items"])
        loot = ("overrides/config/paxi/datapacks/cfa_bunker_rewards/data/underground_bunkers/"
                "loot_tables/chests/underground_bunker/underground_bunker_")
        for tier in ("normal", "supply", "treasure"):
            path = f"{loot}{tier}.json"
            self.assertIn(path, release_files)
            table = json.loads((ROOT / path).read_text(encoding="utf-8"))
            for pool in table["pools"]:
                for entry in pool["entries"]:
                    if entry["type"] == "minecraft:item":
                        self.assertIn(entry["name"], items)

    def test_m320_explosions_break_blocks(self):
        gun = ROOT / "overrides/kubejs/data/tacz/data/guns/m320_data.json"
        release_files = (ROOT / "pack/server-setup-files.txt").read_text(encoding="utf-8").splitlines()
        self.assertIn(gun.relative_to(ROOT).as_posix(), release_files)
        settings = tomllib.loads((ROOT / "overrides/config/tacz-common.toml").read_text(encoding="utf-8"))
        self.assertIs(settings["ammo"]["ExplosiveAmmoDestroysBlock"], True)
        explosion = json.loads(gun.read_text(encoding="utf-8"))["bullet"]["explosion"]
        self.assertIs(explosion["explode"], True)
        self.assertIs(explosion["destroy_block"], True)

    def test_manifest_stays_in_sync_without_original_archive(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        lock = json.loads((ROOT / "pack/files.lock.json").read_text(encoding="utf-8"))
        base = base_inventory(ROOT)
        replacements = curse_replacements(select_additions(lock))
        verify_manifest(manifest, lock, base, replacements)
        manifest["files"].append(manifest["files"][0])
        with self.assertRaises(ValueError):
            verify_manifest(manifest, lock, base, replacements)


class ToolPackagingChecks(unittest.TestCase):
    def test_installer_starts_outside_checkout(self):
        with tempfile.TemporaryDirectory() as temp:
            archive = Path(temp) / "CFA-Server-Setup.zip"
            write_setup_zip(ROOT, archive)
            result = subprocess.run(
                [sys.executable, "-I", "-X", "utf8", str(archive), "--help"],
                cwd=temp, capture_output=True, encoding="utf-8",
            )
            if sys.platform in ("linux", "win32"):
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("--output", result.stdout)
            else:
                self.assertEqual(result.stderr.strip(), "Для установки требуются Linux или Windows и Python 3.11 или новее.")

    def test_packaged_validation_runs_from_instance_root(self):
        with tempfile.TemporaryDirectory() as temp:
            instance = Path(temp)
            shutil.copytree(ROOT / "overrides", instance, dirs_exist_ok=True)
            registry = read(ROOT / "pack/quest-registry.json.gz")
            mods = json.loads((ROOT / "pack/local-mods.json").read_text(encoding="utf-8"))
            inventory = {"mods": mods, "excluded_hashes": []}
            prepare_validation(ROOT, instance, inventory, registry, cfa_texts_only=True)
            for module, *args in (
                ("validate_mods", "--side", "server"),
                ("validate_quests",),
                ("check_localization", "--cfa-texts-only"),
            ):
                with self.subTest(module=module):
                    result = subprocess.run(
                        [sys.executable, "-E", "-X", "utf8", "-m", f"tests.validation.{module}",
                         "--instance", ".", *args],
                        cwd=instance, capture_output=True, encoding="utf-8",
                    )
                    self.assertEqual(result.returncode, 0, result.stderr or result.stdout)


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
        with patch.object(validate_quests, "read_book", return_value=book), self.assertRaises((ValueError, CycleError)):
            check(ROOT / "overrides", self.registry)

    def test_published_book(self):
        report = check(ROOT / "overrides", self.registry)
        self.assertEqual(report["quests"], 285)
        self.assertTrue(report["registry_checked"])

    def test_missing_and_placeholder(self):
        for bad in ["", "missing:thing", "ftbquests:missing_item", "minecraft:air", "#cfa:empty"]:
            with self.subTest(bad=bad):
                self.rejects(lambda b: b["cfa_start"]["quests"][0]["tasks"][0].update(item=bad))

    def test_missing_chapter(self):
        chapters = self.book.copy()
        del chapters["cfa_start"]
        with patch.object(validate_quests, "read_book", return_value=chapters), self.assertRaisesRegex(ValueError, "cfa_start"):
            check(ROOT / "overrides", self.registry)

    def test_unexpected_chapter(self):
        chapters = self.book.copy()
        chapters["eflesh_and_bones"] = {"id": "1234567890ABCDEF", "quests": []}
        with patch.object(validate_quests, "read_book", return_value=chapters):
            with self.assertRaisesRegex(ValueError, "eflesh_and_bones"):
                check(ROOT / "overrides", self.registry)

    def test_upstream_book_is_excluded_for_both_packages(self):
        for prefix in ("", "overrides/"):
            with self.subTest(prefix=prefix):
                quests = prefix + "config/ftbquests/quests/"
                for path in ("chapter_groups.snbt", "data.snbt", "chapters/bunkers.snbt"):
                    self.assertTrue(excluded(quests + path))
                self.assertFalse(excluded(prefix + "config/ftbquests/other.snbt"))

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
    def test_create_integrations_preserve_survival_recipes(self):
        registry = read(ROOT / "pack/quest-registry.json.gz")
        outputs = {item for _, item in registry["recipes"]}
        chapters = read_book(ROOT / "overrides")
        expected = {task["item"] for name in ("cfa_digital", "cfa_defense", "cfa_sea_air")
                    for quest in chapters[name]["quests"] for task in quest["tasks"] if task["type"] == "item"}
        expected.update({"appliedcreate:andesite_pattern_provider", "appliedcreate:brass_pattern_provider",
                         "createpackage:kinetic_pattern_provider", "createpackage:machine_linker"})
        self.assertFalse(expected - outputs)

    def test_empty_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "mods").mkdir()
            client_mod = {"sha256": "0" * 64, "sides": ["client"]}
            self.assertTrue(validate(root, "server", {"mods": [client_mod], "excluded_hashes": []}))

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
            manifest = {"mods": [{"filename": "official.jar", "sha256": digest, "sides": ["client", "server"]}],
                        "excluded_hashes": [], "optional_client_hashes": [digest]}
            for side in ("client", "server"):
                with self.subTest(side=side):
                    jar.write_bytes(data)
                    self.assertEqual(validate(root, side, manifest), [])
                    duplicate = mods / "duplicate.jar"
                    duplicate.write_bytes(data)
                    self.assertTrue(validate(root, side, manifest))
                    duplicate.unlink()
                    jar.write_bytes(b"corrupt")
                    self.assertTrue(validate(root, side, manifest))
            jar.unlink()
            self.assertEqual(validate(root, "client", manifest), [])
            self.assertTrue(validate(root, "server", manifest))
            del manifest["optional_client_hashes"]
            self.assertTrue(validate(root, "client", manifest))


def write_servercore(config):
    core = config / "servercore/config.yml"
    core.parent.mkdir()
    core.write_text("features:\n  disable-spawn-chunks: false\n  autosave-interval: 6000\n"
                    "dynamic:\n  enabled: false\n  target-mspt: 35\n  dynamic-settings:\n"
                    "    - setting: 'CHUNK_TICK_DISTANCE'\n      max: 10\n      min: 2\n"
                    "    - setting: 'MOBCAP_PERCENTAGE'\n      max: 100\n      min: 30\n"
                    "    - setting: 'SIMULATION_DISTANCE'\n      max: 10\n      min: 2\n"
                    "    - setting: 'VIEW_DISTANCE'\n      max: 10\n      min: 2\n"
                    "breeding-cap:\n  enabled: false\n")
    return core


class ServerWorldChecks(unittest.TestCase):
    def test_server_limits_and_first_start_task(self):
        properties = (ROOT / "server/server.properties").read_text(encoding="ascii")
        for line in ("view-distance=8", "simulation-distance=8", "entity-broadcast-range-percentage=75",
                     "network-compression-threshold=512", "sync-chunk-writes=false"):
            self.assertIn(line, properties.splitlines())
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "config"
            config.mkdir()
            (Path(tmp) / "server.properties").write_text(properties)
            for name, caps in (("sporeconfig", [40]), ("fight_or_die_config", [60]), ("dotf_config", [60, 50])):
                (config / f"{name}.toml").write_text("".join(f"\tMobCap = {cap}\n" for cap in caps))
            core = write_servercore(config)
            configure_server_mods(Path(tmp))
            self.assertEqual((config / "sporeconfig.toml").read_text().strip(), "MobCap = 35")
            self.assertEqual((config / "fight_or_die_config.toml").read_text().strip(), "MobCap = 45")
            self.assertEqual((config / "dotf_config.toml").read_text(), "\tMobCap = 45\n\tMobCap = 35\n")
            result = core.read_text()
            self.assertIn("features:\n  disable-spawn-chunks: true\n  autosave-interval: 6000", result)
            self.assertIn("dynamic:\n  enabled: true\n  target-mspt: 35", result)
            self.assertIn("breeding-cap:\n  enabled: false", result)
            for key, high, low in (("CHUNK_TICK_DISTANCE", 10, 8), ("MOBCAP_PERCENTAGE", 100, 100),
                                   ("SIMULATION_DISTANCE", 8, 8),
                                   ("VIEW_DISTANCE", 8, 8)):
                self.assertIn(f"setting: '{key}'\n      max: {high}\n      min: {low}", result)
            self.assertFalse(json.loads((config / "chunky/config.json").read_text())["continueOnRestart"])
            task = (config / "chunky/tasks/minecraft/overworld.properties").read_text()
            self.assertEqual(dict(line.split("=") for line in task.splitlines()), {
                "world": "minecraft:overworld", "shape": "circle", "radius": "4000", "pattern": "region",
                "center-x": "0", "center-z": "0", "cancelled": "false", "chunks": "0", "time": "0",
            })

    def test_servercore_follows_custom_simulation_on_reconfiguration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            core = write_servercore(root / "config")
            for simulation in (4, 8, 12):
                (root / "server.properties").write_text(f"view-distance=12\nsimulation-distance={simulation}\n")
                configure_servercore(root)
                result = core.read_text()
                self.assertEqual(result.count("disable-spawn-chunks: true"), 1)
                self.assertIn(f"setting: 'SIMULATION_DISTANCE'\n      max: {simulation}\n      min: {simulation}", result)
                self.assertIn(f"setting: 'CHUNK_TICK_DISTANCE'\n      max: {max(10, simulation)}\n      min: {simulation}", result)
                configure_servercore(root)
                self.assertEqual(core.read_text(), result)

    def test_servercore_spawn_chunks_only_in_features(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config").mkdir()
            (root / "server.properties").write_text("simulation-distance=8\n")
            core = write_servercore(root / "config")
            template = core.read_text()
            other = "other:\n  disable-spawn-chunks: false\n"
            core.write_text(other + template)
            configure_servercore(root)
            self.assertTrue(core.read_text().startswith(other + "features:\n  disable-spawn-chunks: true\n"))

            for invalid in (template.replace("features:", "other:"),
                            template.replace("  disable-spawn-chunks: false\n", "") + other,
                            template.replace("features:", "features:\n  disable-spawn-chunks: true")):
                with self.subTest(config=invalid):
                    core.write_text(invalid)
                    with self.assertRaisesRegex(ValueError, "features"):
                        configure_servercore(root)
                    self.assertEqual(core.read_text(), invalid)

    def test_java_heap_options_ignore_quoted_property_values(self):
        jvm = '-Dtest="-Xmx2M"\n"-Xms4G"\n-Xmx10G # -Xmx1M\n'
        self.assertEqual(heap_options(jvm), {"s": ("-Xms4G", 4 << 30), "x": ("-Xmx10G", 10 << 30)})

    def test_default_custom_and_overridden_world(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(read_world_name(root), "world")
            properties = "level-name=initial\n# level-name=ignored\nlevel-name = custom world  \n"
            (root / "server.properties").write_text(properties, encoding="utf-8")
            self.assertEqual(list(properties_lines(properties))[2][2], "custom world  ")
            if sys.platform == "win32":
                with self.assertRaises(ValueError):
                    read_world_name(root)
            else:
                self.assertEqual(read_world_name(root), "custom world  ")
            name = " Мир = 🌙"
            (root / "server.properties").write_text("level-name=" + escape_value(name), encoding="ascii")
            self.assertEqual(read_world_name(root), name)
            self.assertEqual(read_world_name(root, override="backup world"), "backup world")
            with self.assertRaises(ValueError):
                read_world_name(root, override="../outside")


class UpgradeChecks(unittest.TestCase):
    def test_retired_quests_merge_progress_without_reopening_claimed_rewards(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config/cfa"
            config.mkdir(parents=True)
            shutil.copyfile(ROOT / "pack/quest-id-migration.json", config / "quest-id-migration.json")
            world = root / "world"
            team = world / "ftbquests/team.snbt"
            team.parent.mkdir(parents=True)
            team.write_text(
                """{
  name: "0BE9E80C4CADD6B1"
  task_progress: {
    "50A30911057D6E0B": 1L
    "4FAD010000000836": 0L
    "4CC32697A1F3EE5E": 1L
    "3858EED9FD1509A8": 1L
    "41C7C4A95F936EB3": 1L
    "7C63A7EECF11F095": 1L
  }
  started: { "0BE9E80C4CADD6B1": 5L "4FAD010000000066": 7L }
  completed: { "0BE9E80C4CADD6B1": 10L "4FAD010000000066": 15L "55276A1A00D635A4": 20L }
  completion_count: { "0BE9E80C4CADD6B1": 1 "4FAD010000000066": 1 }
  claimed_rewards: {
    "00000000-0000-0000-0000-000000000001:4FAD010000000C1E": 21L
    "00000000-0000-0000-0000-000000000002:27ADCB33865FFAED": 22L
    "00000000-0000-0000-0000-000000000003:CFAD010000000C1E": 25L
    "00000000-0000-0000-0000-000000000003:4FAD010000000C1E": 28L
  }
  player_data: {
    "00000000-0000-0000-0000-000000000001": {
      pinned_quests: ["0BE9E80C4CADD6B1", "4FAD010000000066"]
    }
  }
}
""", encoding="utf-8")

            migrate_quest_data(root / "old", root, [world])
            saved = team.read_text(encoding="utf-8")
            result = loads(saved)
            self.assertEqual(result["name"], "0BE9E80C4CADD6B1")
            self.assertEqual(result["task_progress"], {"4FAD010000000836": 1, "3C603A09EDEC1434": 1,
                                                       "3858EED9FD1509A8": 1, "41C7C4A95F936EB3": 1,
                                                       "7C63A7EECF11F095": 1})
            self.assertEqual(result["started"], {"4FAD010000000066": 5})
            self.assertEqual(result["completed"], {"4FAD010000000066": 10, "3C5794C9B50DC4B3": 20})
            self.assertEqual(result["completion_count"], {"4FAD010000000066": 1})
            self.assertEqual(result["claimed_rewards"], {
                "00000000-0000-0000-0000-000000000001:4FAD010000000C1E": 21,
                "00000000-0000-0000-0000-000000000002:27ADCB33865FFAED": 22,
                "00000000-0000-0000-0000-000000000003:4FAD010000000C1E": 25,
            })
            self.assertEqual(next(iter(result["player_data"].values()))["pinned_quests"], ["4FAD010000000066"])
            migrate_quest_data(root / "old", root, [world])
            self.assertEqual(team.read_text(encoding="utf-8"), saved)

    def prepare_profile(self, root, side):
        prepared = root / "prepared"
        (prepared / "mods").mkdir(parents=True)
        shutil.copytree(ROOT / "overrides/config/ftbquests", prepared / "config/ftbquests")
        config = prepared / "config/cfa"
        config.mkdir()
        shutil.copyfile(ROOT / "pack/quest-registry.json.gz", config / "quest-registry.json.gz")
        (config / "quest-id-migration.json").write_text("{}", encoding="utf-8")
        jar = prepared / "mods/example.jar"
        with zipfile.ZipFile(jar, "w") as archive:
            archive.writestr("payload", "example")
        mod = {"filename": jar.name, "sha256": hashlib.sha256(jar.read_bytes()).hexdigest(), "sides": [side]}
        inventory = {"mods": [mod], "excluded_hashes": []}
        (config / "required-mods.json").write_text(json.dumps(inventory), encoding="utf-8")
        return prepared, config

    def test_server_upgrade_preserves_distances_and_chunky_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prepared, config = self.prepare_profile(root, "server")
            report = dict(check(prepared), localization_keys=1)
            (config / "quest-validation.json").write_text(json.dumps(report), encoding="utf-8")
            write_servercore(prepared / "config")
            (prepared / "server.properties").write_text("view-distance=8\nsimulation-distance=8\n")
            tasks = Path("config/chunky/tasks")
            template = prepared / tasks / "minecraft/overworld.properties"
            template.parent.mkdir(parents=True)
            template.write_bytes(b"chunks=0")
            for case, saved in (("missing", None), ("empty", {}), ("nether", {"the_nether": b"chunks=383"}),
                                ("paused", {"overworld": b"chunks=549\ncancelled=true"})):
                with self.subTest(case=case):
                    old = root / f"old-{case}"
                    (old / "mods").mkdir(parents=True)
                    (old / "server.properties").write_text("view-distance=8\nsimulation-distance=5\n")
                    if saved is not None:
                        (old / tasks).mkdir(parents=True)
                        for name, data in saved.items():
                            (old / tasks / "minecraft").mkdir(exist_ok=True)
                            (old / tasks / f"minecraft/{name}.properties").write_bytes(data)
                    output = root / case
                    upgrade(old, prepared, output, "server")
                    core = (output / "config/servercore/config.yml").read_text()
                    self.assertIn("disable-spawn-chunks: true", core)
                    self.assertIn("setting: 'VIEW_DISTANCE'\n      max: 8", core)
                    self.assertIn("setting: 'SIMULATION_DISTANCE'\n      max: 5", core)
                    self.assertTrue((output / tasks).is_dir())
                    actual = {f.stem: f.read_bytes() for f in (output / tasks).rglob("*.properties")}
                    self.assertEqual(actual, {"overworld": b"chunks=0"} if saved is None else saved)
                    self.assertEqual(template.read_bytes(), b"chunks=0")

    def test_upgrade_warns_before_moving_a_world_from_a_removed_mod_profile(self):
        for side in ("client", "server"):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                prepared, config = self.prepare_profile(root, side)
                old = root / "old"
                (old / "mods").mkdir(parents=True)
                (old / "config/cfa").mkdir(parents=True)
                previous = {"mods": [{"mod_ids": ["vs_eureka"], "sides": [side]}]}
                (old / "config/cfa/required-mods.json").write_text(json.dumps(previous), encoding="utf-8")
                if side == "server":
                    (old / "server.properties").write_text("level-name=world\n")
                    write_servercore(prepared / "config")
                else:
                    (old / "options.txt").write_text("lang:ru_ru\n")
                    (prepared / "options.txt").write_text("lang:en_us\n")
                report = dict(check(prepared), localization_keys=1)
                (config / "quest-validation.json").write_text(json.dumps(report), encoding="utf-8")
                world = Path("world" if side == "server" else "saves/test")
                (old / world).mkdir(parents=True)
                (old / world / "level.dat").write_bytes(b"original")
                with self.assertRaisesRegex(ValueError, "vs_eureka"):
                    upgrade(old, prepared, root / "new", side)
                self.assertFalse((root / "new").exists())
                upgrade(old, prepared, root / "new", side, allow_removed_mods=True)
                self.assertEqual((root / "new" / world / "level.dat").read_bytes(), b"original")
                self.assertEqual((old / world / "level.dat").read_bytes(), b"original")

    def test_report_and_client_settings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prepared, config = self.prepare_profile(root, "client")
            old = root / "old"
            (old / "mods").mkdir(parents=True)
            output = root / "output"
            old_options = "lang:ru_ru\nkey_key.jump:key.keyboard.j\nkey_key.voice_chat:key.keyboard.v\n"
            (old / "options.txt").write_text(old_options, encoding="utf-8")
            (prepared / "options.txt").write_text("lang:en_us\nrenderDistance:8\n", encoding="utf-8")

            report = dict(check(prepared), localization_keys=1)
            report_path = config / "quest-validation.json"
            report_path.write_text(json.dumps(dict(report, chapters=0)), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "chapters"):
                upgrade(old, prepared, output, "client")
            self.assertFalse(output.exists())

            report_path.write_text(json.dumps(report), encoding="utf-8")
            upgrade(old, prepared, output, "client")
            self.assertEqual((output / "options.txt").read_text(encoding="utf-8"),
                             "lang:ru_ru\nrenderDistance:8\nkey_key.jump:key.keyboard.j\n")
            saved = (output / "config/cfa/quest-validation.json").read_text(encoding="utf-8")
            self.assertEqual(json.loads(saved), report)


class PublishChecks(unittest.TestCase):
    def test_existing_empty_directory_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            stage, destination = Path(tmp) / "stage", Path(tmp) / "destination"
            stage.mkdir()
            destination.mkdir()
            (stage / "data").write_bytes(b"ready")
            with self.assertRaises(FileExistsError):
                publish(stage, destination)
            self.assertEqual(list(destination.iterdir()), [])
            publish(stage, Path(tmp) / "fresh")
            self.assertEqual((Path(tmp) / "fresh/data").read_bytes(), b"ready")

    def test_failed_jar_publication_restores_previous_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            stage, existing, missing = root / "stage", root / "first.jar", root / "missing/second.jar"
            stage.mkdir()
            existing.write_bytes(b"old")
            (stage / existing.name).write_bytes(b"new")
            (stage / missing.name).write_bytes(b"new")
            with self.assertRaises(OSError):
                publish_files(stage, (existing, missing))
            self.assertEqual(existing.read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
