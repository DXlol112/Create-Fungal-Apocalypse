"""Install the pinned CFA server on Linux or Windows from an executable ZIP."""

import argparse
import hashlib
import json
import logging
import os
import shlex
import shutil
import subprocess
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from server.start import find_java, forge_arguments
from tools.instance.publish_directory import publish
from tools.release.pack_build import (
    assemble_server, base_inventory, checked_registry, configure_server_mods, curse_replacements, digest, fetch,
    prepare_validation, required_mods, select_additions, write_json,
)
from tools.release.server_questions import configure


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
    if sys.platform == "win32":
        return find_java(java_version)
    packages = {"bash": "Bash 4.4+", "python3": "Python 3.11+", "tmux": "tmux",
                "flock": "util-linux", "grep": "grep", "sed": "sed",
                **dict.fromkeys(("dirname", "sha256sum", "tail", "cat", "env", "sleep", "mkdir"), "GNU coreutils")}
    missing = [f"{command} ({package})" for command, package in packages.items() if not shutil.which(command)]
    if missing:
        raise ValueError("Установите инструменты: " + ", ".join(missing))
    if subprocess.run(["python3", "-c", "import sys; sys.exit(sys.version_info < (3, 11))"]).returncode:
        raise ValueError("Установите Python 3.11 или новее как python3")
    if subprocess.run(["bash", "-c", "(( BASH_VERSINFO[0] * 100 + BASH_VERSINFO[1] >= 404 ))"]).returncode:
        raise ValueError("Установите Bash 4.4 или новее")
    return find_java(java_version)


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


def install_forge(java, server, lock, files, work):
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
    args = server / forge_arguments(lock["minecraft"], lock["forge"])
    logging.info("Установка Minecraft %s и Forge %s официальным установщиком", lock["minecraft"], lock["forge"])
    log = work / "forge-install.log"
    with log.open("wb") as stream:
        # Load the local cache metadata alongside the unchanged official installer JAR.
        result = subprocess.run([java, "-Djava.awt.headless=true", "-cp", f"..{os.pathsep}../{jar.name}",
                                 "net.minecraftforge.installer.SimpleInstaller", "--installServer", "--offline"],
                                cwd=server, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode or not args.is_file():
        tail = "\n".join(log.read_text(encoding="utf-8", errors="replace").splitlines()[-25:])
        raise ValueError(f"Forge {version} не установлен. Проверьте доступ к источникам Forge и Mojang.\n{tail}")
    for entry in lock["forge_dependencies"]:
        if digest(libraries / entry["path"]) != entry["sha256"]:
            raise ValueError(f"Forge изменил файл с закреплённым SHA-256: {entry['filename']}")


def install(archive_path, output, cache, downloads, *, aikar=True):
    if os.path.lexists(output):
        raise FileExistsError(f"Каталог назначения уже существует: {output}")
    if cache == output or output in cache.parents:
        raise ValueError("Кеш должен находиться отдельно от каталога назначения")
    if downloads.exists() and not downloads.is_dir():
        raise ValueError(f"Путь --downloads должен быть каталогом: {downloads}")

    confirm_eula()

    with zipfile.ZipFile(archive_path) as bundle:
        lock = json.loads(bundle.read("pack/files.lock.json"))
        template = "user_jvm_args.txt" if aikar else "standard-java17.txt"
        properties, jvm = configure(bundle.read("server/server.properties").decode("utf-8"),
                                    bundle.read(f"server/{template}").decode("utf-8"))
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
        assemble_server(root, lock, stage, files, additions)
        (stage / "server.properties").write_text(properties, encoding="utf-8", newline="\n")
        configure_server_mods(stage)
        inventory = required_mods(root, lock, base_inventory(root), additions, curse_replacements(additions))
        prepare_validation(root, stage, inventory, checked_registry(root, stage), cfa_texts_only=True)
        install_forge(java, stage, lock, files, work)
        (stage / "user_jvm_args.txt").write_text(jvm, encoding="utf-8", newline="\n")
        manager = [sys.executable, "manage.py"] if sys.platform == "win32" else ["bash", "manage.sh"]
        for action in ("validate", "validate-quests"):
            subprocess.run([*manager, action], cwd=stage, check=True)
        (stage / "eula.txt").write_text("eula=true\n", encoding="ascii")
        publish(stage, output)

    print(f"Сервер установлен: {output}")
    if sys.platform == "win32":
        print("Set-Location -LiteralPath '" + str(output).replace("'", "''") + "'")
        if os.environ.get("JAVA_BIN"):
            print("$env:JAVA_BIN = '" + java.replace("'", "''") + "'")
        print(".\\manage.bat start")
        return
    java_env = f"JAVA_BIN={shlex.quote(java)} " if os.environ.get("JAVA_BIN") else ""
    print(f"cd -- {shlex.quote(str(output))} && {java_env}bash manage.sh start")


def main():
    if sys.version_info < (3, 11) or sys.platform not in ("linux", "win32"):
        sys.exit("Для установки требуются Linux или Windows и Python 3.11 или новее.")
    archive_path = Path(sys.argv[0]).resolve()
    xdg_cache = Path(os.environ.get("XDG_CACHE_HOME", ""))
    default_cache = xdg_cache if xdg_cache.is_absolute() else Path.home() / ".cache"
    parser = argparse.ArgumentParser(description="Установка выделенного сервера Create: Fungal Apocalypse")
    parser.add_argument("--output", type=Path, required=True, help="новый каталог сервера")
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--standard-jvm", action="store_false", dest="aikar", help="прежний профиль Java 17 с кучей 4–10 ГиБ")
    profile.add_argument("--aikar", action="store_true", default=True,
                        help="использовать профиль G1 для Java 17 с предварительным выделением кучи (по умолчанию 10 ГиБ)")
    parser.add_argument("--cache", type=Path, default=default_cache / "cfa-server-setup", help="кеш загрузок")
    parser.add_argument("--downloads", type=Path, default=archive_path.parent / "downloads",
                        help="каталог ZIP и JAR, скачанных вручную (по умолчанию downloads рядом с архивом)")
    args = parser.parse_args()
    output = args.output.expanduser().absolute()
    output = output.parent.resolve() / output.name
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        install(archive_path, output, args.cache.expanduser().resolve(), args.downloads.expanduser().resolve(),
                aikar=args.aikar)
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        sys.exit(f"Ошибка установки. {error}")
    except KeyboardInterrupt:
        sys.exit("Установка прервана.")


if __name__ == "__main__":
    main()
