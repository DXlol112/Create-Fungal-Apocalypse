#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

java_bin=${JAVA_BIN:-java}
if ! java_version=$("$java_bin" -version 2>&1) || ! grep -Eq 'version "17([.+"]|$)' <<<"$java_version"; then
  printf 'Для запуска укажите Java 17 в JAVA_BIN.\n' >&2
  exit 1
fi

forge_version=$(<forge-version.txt)
forge_version=${forge_version%$'\r'}
minecraft_version=1.20.1
if [[ -f minecraft-version.txt ]]; then
  minecraft_version=$(<minecraft-version.txt)
  minecraft_version=${minecraft_version%$'\r'}
fi
forge_args="libraries/net/minecraftforge/forge/${minecraft_version}-${forge_version}/unix_args.txt"
if [[ ! -f $forge_args ]]; then
  printf 'Установите Forge %s в эту папку через installer.jar --installServer.\n' "$forge_version" >&2
  exit 1
fi

if [[ ${1:-} == --check ]]; then
  python3 tools/validate_mods.py --side server --instance .
  python3 tools/validate_quests.py --instance .
  exit 0
fi

python3 tools/validate_mods.py --side server --instance .
python3 tools/validate_quests.py --instance .
exec flock --exclusive --nonblock --no-fork --conflict-exit-code 75 .cfa-runtime.lock \
  "$java_bin" @user_jvm_args.txt "@$forge_args" nogui "$@"
