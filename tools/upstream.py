"""Apply scoped changes to the pinned upstream overrides before repository overrides."""
import re
import json
from pathlib import Path
import zipfile


UPSTREAM_GUI_PACK = "TheFungalInfectionResources.zip"
EXCLUDED = (
    "config/voicechat/", "config/voicechat-client.toml", "config/bhmenu-client.toml",
    "config/fancy_hotbar.json5", "config/drippyloadingscreen/", "config/jei/world/",
    "config/fancymenu/", f"config/paxi/resourcepacks/{UPSTREAM_GUI_PACK}",
)


def excluded(path):
    name = path.removeprefix("overrides/")
    return any(name.startswith(rule) if rule.endswith("/") else name == rule for rule in EXCLUDED)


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


def clean(target):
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
        defaults = json.loads((Path(__file__).resolve().parents[1] / "pack/client-options.json").read_text(encoding="utf-8"))
        lines = {}
        for line in options.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(":")
            if key.startswith("key_key.") and any(term in key for term in
                    ("voice_chat", "push_to_talk", "mute_microphone", "whisper", "voicechat")):
                continue
            lines[key] = value
        lines.update(defaults)
        resource_packs = json.loads(lines.get("resourcePacks", "[]"))
        if UPSTREAM_GUI_PACK in resource_packs:
            resource_packs.remove(UPSTREAM_GUI_PACK)
            lines["resourcePacks"] = json.dumps(resource_packs, separators=(",", ":"))
        options.write_text("".join(f"{key}:{value}\n" for key, value in lines.items()), encoding="utf-8")
    oculus = config / "oculus.properties"
    lights = config / "sodiumdynamiclights-client.toml"
    if lights.exists():
        lights.write_text(re.sub(r'(?m)^(\s*mode\s*=\s*)"OFF"', r'\1"FAST"',
                                 lights.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    if oculus.exists():
        oculus.write_text(re.sub(r"(?m)^enableShaders=.*$", "enableShaders=false",
                                 oculus.read_text(encoding="utf-8")), encoding="utf-8")
