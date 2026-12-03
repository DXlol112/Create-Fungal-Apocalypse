"""Apply scoped changes to the pinned upstream overrides before repository overrides."""
import re
import json
from pathlib import Path
import shutil
import zipfile


EXCLUDED = (
    "config/voicechat/", "config/voicechat-client.toml", "config/bhmenu-client.toml",
    "config/fancy_hotbar.json5", "config/drippyloadingscreen/", "config/jei/world/",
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
    layout = config / "fancymenu/customization/title_screen_layout.txt"
    if layout.exists():
        def edit(match):
            block = match[0]
            if (("label = Create a Server\n" in block and "bisecthosting.com/" in block) or
                    "anchor_point_element = ccbc3478-0b09-4f70-8af4-7620fca96d24-1747138376200" in block):
                return ""
            if "source = [source:local]/config/fancymenu/assets/title_and_logo.png\n" in block:
                # The singleplayer button is eight units above center even on a 240-unit GUI.
                geometry = {"x": 36, "y": -108, "width": 128, "height": 104}
                return re.sub(r"(?m)^  (x|y|width|height) = -?\d+$",
                              lambda m: f"  {m[1]} = {geometry[m[1]]}", block)
            if "anchor_point = mid-left\n" in block:
                return re.sub(r"(?m)^(  y = )(110|133)$", lambda m: m[1] + str(int(m[2]) - 27), block)
            return block
        layout.write_text(re.sub(r"(?ms)^(?:element|vanilla_button) \{\n.*?^\}\n", edit,
                                 layout.read_text(encoding="utf-8")), encoding="utf-8")

    pack = config / "paxi/resourcepacks/TheFungalInfectionResources.zip"
    if pack.is_file():
        temp = pack.with_suffix(".tmp")
        with zipfile.ZipFile(pack) as src, zipfile.ZipFile(temp, "w") as dst:
            for info in src.infolist():
                if info.filename.startswith("assets/fancy_hotbar/") or info.filename in {
                    "assets/minecraft/textures/gui/widgets.png", "assets/minecraft/textures/gui/icons.png"
                }:
                    continue
                dst.writestr(info, src.read(info))
        shutil.copyfile(temp, pack)
        temp.unlink()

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
        options.write_text("".join(f"{key}:{value}\n" for key, value in lines.items()), encoding="utf-8")
    oculus = config / "oculus.properties"
    lights = config / "sodiumdynamiclights-client.toml"
    if lights.exists():
        lights.write_text(re.sub(r'(?m)^(\s*mode\s*=\s*)"OFF"', r'\1"FAST"',
                                 lights.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    if oculus.exists():
        oculus.write_text(re.sub(r"(?m)^enableShaders=.*$", "enableShaders=false",
                                 oculus.read_text(encoding="utf-8")), encoding="utf-8")
