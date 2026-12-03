"""Compile the pack's Forge extension against the installed 1.20.1 SRG classpath."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import zipfile


def assemble(dest, files):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w") as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--classpath-file", type=Path, required=True, help="One platform-separated javac classpath")
    parser.add_argument("--javac", default="javac")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    forge = root / "tools/forge"
    target = root / "overrides/mods"
    resources = {p.relative_to(forge / "resources").as_posix(): p.read_bytes()
                 for p in (forge / "resources").rglob("*") if p.is_file()}
    resources["META-INF/MANIFEST.MF"] = b"Manifest-Version: 1.0\r\nMixinConfigs: cfa.client.mixins.json\r\n\r\n"
    with TemporaryDirectory() as tmp:
        cp = args.classpath_file.read_text(encoding="utf-8").strip().replace("\\", "/")
        argument = Path(tmp) / "javac.args"
        argument.write_text(f'--release 17 -encoding UTF-8 -proc:none -classpath "{cp}"', encoding="utf-8")
        subprocess.run([args.javac, "@" + str(argument), "-d", tmp, *sorted((forge / "src").rglob("*.java"))], check=True)
        for file in Path(tmp).rglob("*.class"):
            resources[file.relative_to(tmp).as_posix()] = file.read_bytes()
    guard = target / "cfa-validator-1.0.0.jar"
    assemble(guard, resources)
    companion = target / "cfa-profile-1.0.0.jar"
    assemble(companion, {"pack.mcmeta": resources["pack.mcmeta"], "META-INF/mods.toml": b'''modLoader="lowcodefml"
loaderVersion="[47,48)"
license="See pack license"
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
'''})
    rows = []
    for path, modid in ((guard, "cfa_validator"), (companion, "cfa_profile")):
        rows.append(dict(filename=path.name, mod_ids=[modid], version="1.0.0", sides=["client", "server"],
                         source="tools/forge", sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (root / "pack/local-mods.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
