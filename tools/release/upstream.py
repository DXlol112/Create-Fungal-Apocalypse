"""Adapt data from the pinned upstream packages to the CFA profiles."""
import json
import re
import zipfile
from tools.instance.client_options import read_options, without_voice_bindings, write_options


UPSTREAM_GUI_PACK = "TheFungalInfectionResources.zip"
EXCLUDED = (
    "config/voicechat/", "config/voicechat-client.toml", "config/bhmenu-client.toml",
    "config/fancy_hotbar.json5", "config/drippyloadingscreen/", "config/jei/world/",
    "config/fancymenu/", f"config/paxi/resourcepacks/{UPSTREAM_GUI_PACK}",
    "config/ftbquests/quests/",
    "config/paxi/datapacks/ImmersiveBunkerItems.zip", "config/paxi/datapacks/TBMG.jar",
)


def excluded(path):
    name = path.removeprefix("overrides/")
    return any(name.startswith(rule) if rule.endswith("/") else name == rule for rule in EXCLUDED)


def patch_server_limits(config, view, simulation):
    # Keep upstream comments and all settings outside the selected sections.
    for name, caps in {
        "sporeconfig.toml": {40: 35},
        "fight_or_die_config.toml": {60: 45},
        "dotf_config.toml": {60: 45, 50: 35},
    }.items():
        path = config / name
        text = path.read_text(encoding="utf-8")
        for old, new in caps.items():
            text, count = re.subn(rf"(?m)^([ \t]*)MobCap = {old}$", rf"\g<1>MobCap = {new}", text)
            if count != 1:
                raise ValueError(f"{name}: ожидался один MobCap = {old}")
        path.write_text(text, encoding="utf-8", newline="\n")

    path = config / "servercore/config.yml"
    text = path.read_text(encoding="utf-8")
    section = re.search(r"(?ms)^dynamic:\n.*?(?=^[^\s#]|\Z)", text)
    if not section:
        raise ValueError("В ServerCore отсутствует секция dynamic")
    dynamic = section[0]
    changes = {
        r"  enabled: (?:true|false)": "  enabled: true",
        r"  target-mspt: \d+": "  target-mspt: 35",
    }
    for setting, low, high in (("MOBCAP_PERCENTAGE", 50, 100),
                               ("SIMULATION_DISTANCE", 3, simulation),
                               ("VIEW_DISTANCE", 5, view)):
        key = f"    - setting: '{setting}'"
        changes[key + r"\n      max: \d+\n      min: \d+"] = f"{key}\n      max: {high}\n      min: {min(low, high)}"
    for pattern, replacement in changes.items():
        dynamic, count = re.subn(rf"(?m)^{pattern}$", replacement, dynamic)
        if count != 1:
            raise ValueError(f"Изменилась секция dynamic ServerCore: {pattern}")
    path.write_text(text[:section.start()] + dynamic + text[section.end():], encoding="utf-8", newline="\n")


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


def patch_bcc(instance, version):
    config = instance / "config/bcc-common.toml"
    content = config.read_text(encoding="utf-8")
    content = re.sub(r'(?m)^([ \t]*modpackName[ \t]*=[ \t]*).+$',
                     r'\g<1>"Create: Fungal Apocalypse"', content)
    content = re.sub(r'(?m)^([ \t]*modpackVersion[ \t]*=[ \t]*).+$',
                     lambda match: match[1] + json.dumps(version), content)
    config.write_text(content, encoding="utf-8")
