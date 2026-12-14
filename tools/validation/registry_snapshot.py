"""Bind the live Forge export to the server JARs and pack-owned recipe inputs."""
import argparse
import gzip
import hashlib
import json
import zipfile
from pathlib import Path

RUNTIME_BUNKER_PLACEMENT = ("config/paxi/datapacks/cfa_bunkers/data/underground_bunkers/"
                            "worldgen/structure_set/minor_structures.json")


def zip_contents_digest(path):
    with zipfile.ZipFile(path) as archive:
        records = []
        for member in sorted(archive.infolist(), key=lambda entry: entry.filename):
            if member.is_dir() or (path.name == "bgy_ag_v1.0.0.zip" and member.filename == "README.md"):
                continue
            with archive.open(member) as stream:
                records.append((member.filename, hashlib.file_digest(stream, "sha256").hexdigest()))
    return hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()


def fingerprint(instance):
    patterns = ("mods/*.jar", "kubejs/server_scripts/**/*", "kubejs/startup_scripts/**/*",
                "kubejs/data/**/*", "config/paxi/datapacks/**/*", "tacz/*.zip")
    entries = []
    for pattern in patterns:
        for path in sorted(instance.glob(pattern), key=lambda path: path.relative_to(instance).as_posix().lower()):
            if not path.is_file() or path.suffix == ".jar" and path.name in {
                    "cfa-validator-1.0.0.jar", "cfa-profile-1.0.0.jar"}:
                continue
            name = path.relative_to(instance).as_posix()
            if name == RUNTIME_BUNKER_PLACEMENT:
                # This generated override affects structure placement, outside the quest export.
                continue
            if path.suffix == ".zip":
                # The local BgyAg build uses the host ZIP implementation.
                checksum = zip_contents_digest(path)
            elif path.suffix in {".js", ".json", ".mcmeta", ".mcfunction"}:
                checksum = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            else:
                with path.open("rb") as stream:
                    checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            # KubeJS creates its bundled Hello World on the first launch.
            if (name, checksum) == ("kubejs/startup_scripts/example.js",
                    "395c96d3ddd178821db851f387e91560e606ea752177f66d2016f12bd0542b8f"):
                continue
            entries.append((name, checksum))
    return hashlib.sha256(json.dumps(entries, separators=(",", ":")).encode()).hexdigest()


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def capture(instance, dest):
    data = json.loads((instance / "local/cfa-quest-registry.json").read_text(encoding="utf-8"))
    data = {key: sorted(data[key]) for key in ("items", "entities", "recipes")}
    if not all(data.values()):
        raise ValueError("Пустой экспорт Forge")
    data["fingerprint"] = fingerprint(instance)
    dest.write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("pack/quest-registry.json.gz"))
    args = parser.parse_args()
    capture(args.instance, args.output)
