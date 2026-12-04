"""Adapt data from the pinned upstream packages to the CFA profiles."""
import json
import re
import zipfile
from client_options import read_options, without_voice_bindings, write_options
from quest_snbt import loads
from validate_quests import LEGACY_GROUP_CHAPTERS, LEGACY_QUEST_GROUP


BUNKER_JAR = "UndergroundBunkers-1.0.5-1.20.x-forge.jar"
BUNKER_ENTRY = "data/underground_bunkers/worldgen/structure_set/minor_structures.json"
BUNKER_DATAPACK = f"config/paxi/datapacks/cfa_bunkers/{BUNKER_ENTRY}"
UPSTREAM_GUI_PACK = "TheFungalInfectionResources.zip"
EXCLUDED = (
    "config/voicechat/", "config/voicechat-client.toml", "config/bhmenu-client.toml",
    "config/fancy_hotbar.json5", "config/drippyloadingscreen/", "config/jei/world/",
    "config/fancymenu/", f"config/paxi/resourcepacks/{UPSTREAM_GUI_PACK}",
)


def excluded(path):
    name = path.removeprefix("overrides/")
    return any(name.startswith(rule) if rule.endswith("/") else name == rule for rule in EXCLUDED)


def without_xenon_darkness(config):
    # Vulcan's flashlight needs the scene's ambient light to brighten unlit surfaces.
    sections = re.split(rb"(?m)^(?=[ \t]*\[)", config)
    for index, section in enumerate(sections):
        if section.partition(b"\n")[0].strip() != b"[xenonextras.quality.darkness]":
            continue
        sections[index], count = re.subn(rb'(?m)^([ \t]*mode[ \t]*=[ \t]*)"[A-Z_]+"',
                                         rb'\g<1>"OFF"', section)
        if count == 1:
            return b"".join(sections)
        break
    raise ValueError("Не найдено однозначное значение режима True Darkness в config/xenon++.toml")


def patch_client_moon_phases(target, profile):
    config = target / "config/vd-client.toml"
    section = profile.read_text(encoding="utf-8").rstrip() + "\n\n"
    updated, count = re.subn(r"(?ms)^\[moon_phase_darkness\]\n.*?(?=^\[|\Z)", section,
                             config.read_text(encoding="utf-8"))
    if count != 1:
        raise ValueError(f"Не найдена однозначная секция фаз Луны: {config.name}")
    config.write_text(updated, encoding="utf-8")


def fix_pneumaticcraft_guide(jar, target):
    entry = "assets/pneumaticcraft/patchouli_books/book/en_us/entries/base_concepts/upgrades.json"
    with zipfile.ZipFile(jar) as archive:
        book_entry = json.loads(archive.read(entry))
        archive.getinfo("data/pneumaticcraft/recipes/radiation_shield_mekanism.json")
    page = next(page for page in book_entry["pages"] if page.get("anchor") == "radiation_shielding")
    page["recipe"] = "pneumaticcraft:radiation_shield_mekanism"
    destination = target / "kubejs" / entry
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(book_entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def clean(target, client_options):
    config = target / "config"
    jei = config / "jei/jei-client.ini"
    if jei.exists():
        before, section = jei.read_text(encoding="utf-8").split("[IngredientList]")
        ingredients, bookmarks = section.split("[BookmarkList]")
        ingredients = re.sub(r"MaxRows = \d+", "MaxRows = 100", ingredients)
        ingredients = re.sub(r"MaxColumns = \d+", "MaxColumns = 18", ingredients)
        jei.write_text(before + "[IngredientList]" + ingredients + "[BookmarkList]" + bookmarks, encoding="utf-8")

    options = config / "yosby/options.txt"
    if options.is_file():
        defaults = json.loads(client_options.read_text(encoding="utf-8"))
        lines = without_voice_bindings(read_options(options))
        lines.update(defaults)
        resource_packs = json.loads(lines.get("resourcePacks", "[]"))
        if UPSTREAM_GUI_PACK in resource_packs:
            resource_packs.remove(UPSTREAM_GUI_PACK)
            lines["resourcePacks"] = json.dumps(resource_packs, separators=(",", ":"))
        write_options(options, lines)
    oculus = config / "oculus.properties"
    lights = config / "sodiumdynamiclights-client.toml"
    if lights.exists():
        lights.write_text(re.sub(r'(?m)^(\s*mode\s*=\s*)"OFF"', r'\1"FAST"',
                                 lights.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    if oculus.exists():
        oculus.write_text(re.sub(r"(?m)^enableShaders=.*$", "enableShaders=false",
                                 oculus.read_text(encoding="utf-8")), encoding="utf-8")


def add_cfa_quest_groups(server):
    # Keep upstream quest IDs and text. Add CFA groups to the downloaded book.
    quests = server / "config/ftbquests/quests"
    groups = quests / "chapter_groups.snbt"
    anchor = "\tchapter_groups: [\n"
    content = groups.read_text(encoding="utf-8")
    if content.count(anchor) != 1:
        raise ValueError(f"Не найдена исходная группа квестов: {groups.name}")
    authored = ('\t\t{ id: "0CFA010000000001", title: "{cfa.group.main}" }\n'
                '\t\t{ id: "0CFA010000000002", title: "{cfa.group.side}" }\n')
    groups.write_text(content.replace(anchor, anchor + authored, 1), encoding="utf-8")


def assign_legacy_quest_groups(instance):
    chapters = instance / "config/ftbquests/quests/chapters"
    for name in LEGACY_GROUP_CHAPTERS:
        chapter = chapters / f"{name}.snbt"
        content = chapter.read_text(encoding="utf-8")
        if loads(content).get("group") == LEGACY_QUEST_GROUP:
            continue
        updated, count = re.subn(r'(?m)^([ \t]*group:[ \t]*)""$', rf'\g<1>"{LEGACY_QUEST_GROUP}"', content)
        if count != 1:
            raise ValueError(f"Не найдена исходная группа главы: {chapter.name}")
        chapter.write_text(updated, encoding="utf-8")


def patch_bcc(instance, version):
    config = instance / "config/bcc-common.toml"
    content = config.read_text(encoding="utf-8")
    content = re.sub(r'(?m)^([ \t]*modpackName[ \t]*=[ \t]*).+$',
                     r'\g<1>"Create: Fungal Apocalypse"', content)
    content = re.sub(r'(?m)^([ \t]*modpackVersion[ \t]*=[ \t]*).+$',
                     lambda match: match[1] + json.dumps(version), content)
    config.write_text(content, encoding="utf-8")


def write_bunker_datapack(root, server):
    with zipfile.ZipFile(server / "mods" / BUNKER_JAR) as archive:
        structures = json.loads(archive.read(BUNKER_ENTRY))
    settings = json.loads((root / "pack/bunker-placement.json").read_text(encoding="utf-8"))
    placement = structures["placement"]
    structures["placement"] = {"type": placement["type"], **placement, **settings}
    destination = server / BUNKER_DATAPACK
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(structures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
