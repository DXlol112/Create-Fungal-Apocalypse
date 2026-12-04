"""Install the pinned CFA server on Linux from an executable ZIP."""

import argparse
import ctypes
import errno
import hashlib
import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory


def confirm_eula():
    while True:
        try:
            answer = input("Minecraft EULA [y — принять, n — отменить установку, r — прочитать] ").strip().lower()
        except EOFError:
            answer = "n"
        if answer == "y":
            return
        if answer == "n":
            sys.exit("Установка отменена.")
        if answer == "r":
            print("Прочитайте Minecraft EULA на https://www.minecraft.net/en-us/eula")
        else:
            print("Введите y, n или r.")


def check_tools(java_version):
    packages = {"bash": "Bash 4.4+", "python3": "Python 3.11+", "tmux": "tmux",
                "flock": "util-linux", "grep": "grep", "sed": "sed",
                **dict.fromkeys(("dirname", "sha256sum", "tail", "cat", "env", "sleep"), "GNU coreutils")}
    missing = [f"{command} ({package})" for command, package in packages.items() if not shutil.which(command)]
    if missing:
        raise ValueError("Установите инструменты: " + ", ".join(missing))
    if subprocess.run(["python3", "-c", "import sys; sys.exit(sys.version_info < (3, 11))"]).returncode:
        raise ValueError("Установите Python 3.11 или новее как python3")
    if subprocess.run(["bash", "-c", "(( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] >= 404 ))"]).returncode:
        raise ValueError("Установите Bash 4.4 или новее")
    local_java = Path.home() / ".local/opt/cfa-java17/bin/java"
    requested = os.environ.get("JAVA_BIN") or (str(local_java) if os.access(local_java, os.X_OK) else "java")
    java = shutil.which(requested)
    if java:
        java = os.path.abspath(java)
        version = subprocess.run([java, "-version"], capture_output=True, text=True)
        if version.returncode == 0 and re.search(rf'version "{java_version}(?:[.+"]|$)', version.stderr + version.stdout):
            return java
    raise ValueError(f"Установите Java {java_version} и укажите её в JAVA_BIN. Проверено: {requested}")


def resolve_downloads(entries, cache, downloads, fetch):
    def acquire(entry):
        try:
            return fetch(entry, cache, downloads), None
        except (OSError, ValueError) as error:
            return None, error

    cache.mkdir(parents=True, exist_ok=True)
    files = {}
    failures = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for entry, (path, error) in zip(entries, pool.map(acquire, entries)):
            if error is None:
                files[entry["filename"]] = path
            else:
                failures.append(f'  {entry["filename"]}\n    {entry.get("source", entry["url"])}\n'
                                f'    SHA-256 {entry["sha256"]}\n    {error}')
    if failures:
        raise ValueError("Загрузите или замените файлы из списка и повторите установку:\n"
                         + "\n".join(failures) + f"\nКаталог для --downloads: {downloads}")
    return files


def apply_inherited_changes(server, lock):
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
    for name in ("bunkers", "the_infection"):
        chapter = quests / "chapters" / f"{name}.snbt"
        content = chapter.read_text(encoding="utf-8")
        chapter.write_text(content.replace('\n\tgroup: ""\n', '\n\tgroup: "293A24E038372106"\n', 1),
                           encoding="utf-8")

    config = server / "config/bcc-common.toml"
    content = config.read_text(encoding="utf-8")
    content = re.sub(r'(?m)^([ \t]*modpackName[ \t]*=[ \t]*).+$',
                     r'\g<1>"Create: Fungal Apocalypse"', content)
    content = re.sub(r'(?m)^([ \t]*modpackVersion[ \t]*=[ \t]*).+$',
                     lambda match: match[1] + json.dumps(lock["version"]), content)
    config.write_text(content, encoding="utf-8")

    # Modify the structure set locally using the one in the pinned mod JAR.
    entry = "data/underground_bunkers/worldgen/structure_set/minor_structures.json"
    with zipfile.ZipFile(server / "mods/UndergroundBunkers-1.0.5-1.20.x-forge.jar") as archive:
        structures = json.loads(archive.read(entry))
    placement = structures["placement"]
    structures["placement"] = {"type": placement.pop("type"), **placement, "frequency": 0.5,
                               "frequency_reduction_method": "default"}
    destination = server / "config/paxi/datapacks/cfa_bunkers" / entry
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(structures, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def install_forge(java, server, lock, files, work):
    from pack_build import digest, write_json

    installer = files[lock["forge_installer"]["filename"]]
    jar = work / installer.name
    shutil.copyfile(installer, jar)
    with zipfile.ZipFile(jar) as archive:
        profile = json.loads(archive.read("install_profile.json"))
    libraries = server / "libraries"
    for entry in lock["forge_dependencies"]:
        dest = libraries / entry["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(files[entry["filename"]], dest)
        if entry.get("forge_output") == "MOJMAPS":
            # Forge's cache accepts an output only when its processor declares a SHA-1.
            with dest.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha1").hexdigest()
            processor = next(p for p in profile["processors"] if p["args"][:2] == ["--task", "DOWNLOAD_MOJMAPS"])
            processor["outputs"] = {"{MOJMAPS}": checksum}
    write_json(work / "install_profile.json", profile)
    version = f"{lock['minecraft']}-{lock['forge']}"
    args = libraries / "net/minecraftforge/forge" / version / "unix_args.txt"
    logging.info("Установка Minecraft %s и Forge %s официальным установщиком", lock["minecraft"], lock["forge"])
    log = work / "forge-install.log"
    with log.open("wb") as stream:
        # Load the local cache metadata alongside the unchanged official installer JAR.
        result = subprocess.run([java, "-Djava.awt.headless=true", "-cp", f"..:../{jar.name}",
                                 "net.minecraftforge.installer.SimpleInstaller", "--installServer", "--offline"],
                                cwd=server, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode or not args.is_file():
        tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
        raise ValueError(f"Forge {version} не установлен. Проверьте доступ к источникам Forge и Mojang.\n{tail}")
    for entry in lock["forge_dependencies"]:
        if digest(libraries / entry["path"]) != entry["sha256"]:
            raise ValueError(f"Forge изменил файл с закреплённым SHA-256: {entry['filename']}")


def publish_new(stage, output):
    # Linux renameat2 with RENAME_NOREPLACE prevents replacing even an empty directory.
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    if rename is None:
        raise OSError("Для безопасной публикации требуется Linux с поддержкой renameat2")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(-100, os.fsencode(stage), -100, os.fsencode(output), 1):
        code = ctypes.get_errno()
        if code == errno.EEXIST:
            raise FileExistsError(f"Каталог назначения уже существует: {output}")
        raise OSError(code, os.strerror(code), str(output))


def install(archive_path, output, cache, downloads):
    if os.path.lexists(output):
        raise FileExistsError(f"Каталог назначения уже существует: {output}")
    if cache == output or output in cache.parents:
        raise ValueError("Кеш должен находиться отдельно от каталога назначения")
    if downloads.exists() and not downloads.is_dir():
        raise ValueError(f"Путь --downloads должен быть каталогом: {downloads}")

    confirm_eula()

    from pack_build import (assemble_server, base_inventory, checked_registry, curse_replacements, fetch,
                            prepare_validation, required_mods, select_additions)

    with zipfile.ZipFile(archive_path) as bundle:
        lock = json.loads(bundle.read("pack/files.lock.json"))
    java = check_tools(lock["java"])
    additions = select_additions(lock)
    installer = lock["forge_installer"]
    if installer["filename"] != f"forge-{lock['minecraft']}-{lock['forge']}-installer.jar":
        raise ValueError("Установщик Forge не соответствует закреплённому профилю")
    entries = [lock["base"]["server"], installer, *lock["forge_dependencies"],
               *[row for row in additions if row["side"] != "client"]]
    logging.info("Проверка SHA-256 и загрузка файлов профиля %s", lock["version"])
    files = resolve_downloads(entries, cache, downloads, fetch)

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".cfa-setup-", dir=output.parent) as temp:
        work = Path(temp)
        root = work / "payload"
        with zipfile.ZipFile(archive_path) as bundle:
            bundle.extractall(root)
        stage = work / "server"
        assemble_server(root, lock, stage, files, additions, {})
        apply_inherited_changes(stage, lock)
        inventory = required_mods(root, lock, base_inventory(root), additions, curse_replacements(additions))
        prepare_validation(root, stage, inventory, checked_registry(root, stage), cfa_texts_only=True)
        install_forge(java, stage, lock, files, work)
        for action in ("validate", "validate-quests"):
            subprocess.run(["bash", "manage.sh", action], cwd=stage, check=True)
        (stage / "eula.txt").write_text("eula=true\n", encoding="ascii")
        publish_new(stage, output)

    print(f"Сервер установлен: {output}")
    java_env = f"JAVA_BIN={shlex.quote(java)} " if os.environ.get("JAVA_BIN") else ""
    print(f"cd -- {shlex.quote(str(output))} && {java_env}bash manage.sh start")


def main():
    if sys.version_info < (3, 11) or sys.platform != "linux":
        sys.exit("Для установки требуются Linux и Python 3.11 или новее.")
    archive_path = Path(sys.argv[0]).resolve()
    sys.path.insert(0, f"{archive_path}/tools")
    xdg_cache = Path(os.environ.get("XDG_CACHE_HOME", ""))
    default_cache = xdg_cache if xdg_cache.is_absolute() else Path.home() / ".cache"
    parser = argparse.ArgumentParser(description="Установка выделенного сервера Create: Fungal Apocalypse")
    parser.add_argument("--output", type=Path, required=True, help="новый каталог сервера")
    parser.add_argument("--cache", type=Path, default=default_cache / "cfa-server-setup", help="кеш загрузок")
    parser.add_argument("--downloads", type=Path, default=archive_path.parent / "downloads",
                        help="каталог ZIP и JAR, скачанных вручную (по умолчанию downloads рядом с архивом)")
    args = parser.parse_args()
    output = args.output.expanduser().absolute()
    output = output.parent.resolve() / output.name
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        install(archive_path, output, args.cache.expanduser().resolve(), args.downloads.expanduser().resolve())
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка установки. {error}")
    except KeyboardInterrupt:
        sys.exit("Установка прервана.")


if __name__ == "__main__":
    main()
