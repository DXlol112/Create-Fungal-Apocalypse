"""Bind the live Forge export to the server JARs and pack-owned recipe inputs."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path


def fingerprint(instance):
    patterns = ("mods/*.jar", "kubejs/server_scripts/**/*", "kubejs/startup_scripts/**/*",
                "kubejs/data/**/*", "config/paxi/datapacks/**/*", "tacz/*.zip")
    entries = []
    for pattern in patterns:
        for path in sorted(instance.glob(pattern)):
            if not path.is_file() or path.suffix == ".jar" and path.name in {
                    "cfa-validator-1.0.0.jar", "cfa-profile-1.0.0.jar"}:
                continue
            with path.open("rb") as stream:
                name = path.relative_to(instance).as_posix()
                if path.suffix in {".js", ".json", ".mcmeta", ".mcfunction"}:
                    checksum = hashlib.sha256(stream.read().replace(b"\r\n", b"\n")).hexdigest()
                else:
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
