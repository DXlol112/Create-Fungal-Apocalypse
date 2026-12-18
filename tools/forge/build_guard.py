"""Compile the pack's Forge extension against the installed 1.20.1 SRG classpath."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib
from tempfile import TemporaryDirectory
import zipfile


def assemble(dest, files):
    with zipfile.ZipFile(dest, "x") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    with zipfile.ZipFile(dest) as archive:
        if set(archive.namelist()) != files.keys() or archive.testzip() is not None:
            raise ValueError(f"Ошибка проверки {dest.name}")
    with dest.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compile_guard(forge, stage, classpath, javac):
    # VS ships these compile-time types as nested Forge dependencies. Keep them out of our JAR.
    for entry in classpath.split(os.pathsep):
        if not Path(entry).name.startswith("valkyrienskies-") or not Path(entry).is_file():
            continue
        with zipfile.ZipFile(entry) as vs:
            for name in vs.namelist():
                if name.startswith(("META-INF/jars/joml-primitives-", "META-INF/jars/api-", "META-INF/jars/util-")) and name.endswith(".jar"):
                    nested = stage / Path(name).name
                    nested.write_bytes(vs.read(name))
                    classpath += os.pathsep + nested.as_posix()
        break
    resources = {p.relative_to(forge / "resources").as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
                 for p in (forge / "resources").rglob("*") if p.is_file()}
    resources["META-INF/MANIFEST.MF"] = (b"Manifest-Version: 1.0\r\n"
                                         b"MixinConfigs: cfa.client.mixins.json,cfa.spore.mixins.json\r\n\r\n")
    classes = stage / "classes"
    classes.mkdir()
    argument = stage / "javac.args"
    argument.write_text(f'--release 17 -encoding UTF-8 -proc:none -classpath "{classpath}"', encoding="utf-8")
    sources = sorted((forge / "src").rglob("*.java"))
    subprocess.run([javac, "@" + str(argument), "-d", classes, *sources], check=True)
    for file in classes.rglob("*.class"):
        resources[file.relative_to(classes).as_posix()] = file.read_bytes()
    if "cfa/PackGuard.class" not in resources:
        raise ValueError("javac не создал класс cfa.PackGuard")
    return resources


def publish_files(stage, destinations):
    backups = stage / "previous"
    backups.mkdir()
    for destination in destinations:
        if destination.exists():
            shutil.copy2(destination, backups / destination.name)

    published = []
    try:
        for destination in destinations:
            (stage / destination.name).replace(destination)
            published.append(destination)
    except (OSError, KeyboardInterrupt):
        for destination in reversed(published):
            backup = backups / destination.name
            if backup.exists():
                backup.replace(destination)
            else:
                destination.unlink()
        raise


def build_guard(root, classpath, javac):
    forge = root / "tools/forge"
    target = root / "overrides/mods"
    inventory = root / "pack/local-mods.json"
    with TemporaryDirectory(prefix=".cfa-guard-", dir=root) as tmp:
        stage = Path(tmp)
        resources = compile_guard(forge, stage, classpath, javac)
        template = (root / "overrides/defaultconfigs/cfa-spore-combat.toml").read_text(encoding="utf-8")
        comments = {}
        lines = template.splitlines()
        for previous, line in zip(lines, lines[1:]):
            if previous.startswith("# ") and "=" in line and not line.startswith("#"):
                comments[line.partition("=")[0].strip()] = previous[2:]
        schema = {"mobs": tomllib.loads(template)["mobs"], "comments": comments}
        resources["cfa/spore-defaults.json"] = json.dumps(schema, sort_keys=True).encode()
        resources["cfa/bunker-placement.json"] = (root / "pack/bunker-placement.json").read_bytes()
        resources["LICENSE"] = (root / "LICENSE").read_bytes()
        guard = target / "cfa-validator-1.0.0.jar"
        companion = target / "cfa-profile-1.0.0.jar"
        profile = {"pack.mcmeta": resources["pack.mcmeta"], "LICENSE": resources["LICENSE"],
                   "META-INF/mods.toml": b'''modLoader="lowcodefml"
loaderVersion="[47,48)"
license="GPL-3.0-only"
[[mods]]
modId="cfa_profile"
version="1.0.0"
displayName="CFA Official Profile"
[[dependencies.cfa_profile]]
modId="cfa_validator"
mandatory=true
versionRange="[1.0.0]"
ordering="AFTER"
side="BOTH"
'''}
        rows = []
        for path, modid, files in ((guard, "cfa_validator", resources), (companion, "cfa_profile", profile)):
            checksum = assemble(stage / path.name, files)
            rows.append(dict(filename=path.name, mod_ids=[modid], version="1.0.0", sides=["client", "server"],
                             source="tools/forge", sha256=checksum))
        (stage / inventory.name).write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
        target.mkdir(parents=True, exist_ok=True)
        publish_files(stage, (guard, companion, inventory))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--classpath-file", type=Path, required=True, help="One platform-separated javac classpath")
    parser.add_argument("--javac", default="javac")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    classpath = args.classpath_file.read_text(encoding="utf-8").strip().replace("\\", "/")
    build_guard(root, classpath, args.javac)


if __name__ == "__main__":
    main()
