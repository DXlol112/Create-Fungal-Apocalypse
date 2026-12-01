#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

exec 8>.cfa-runtime.lock
if ! flock --exclusive --nonblock 8; then
  printf 'Сначала остановите сервер или дождитесь окончания резервного копирования.\n' >&2
  exit 1
fi

server_root=$(pwd -P)
world=${WORLD_DIR:-world}
if [[ ! -d $world || -L $world || $world == */* || $world == . || $world == .. ]]; then
  printf 'Укажите имя папки мира в WORLD_DIR. Остановите сервер перед резервным копированием.\n' >&2
  exit 1
fi

backup_dir=${BACKUP_DIR:-"$server_root/backups"}
mkdir -p -- "$backup_dir"
backup_dir=$(cd -- "$backup_dir" && pwd -P)
paths=("$world")
for path in config defaultconfigs kubejs tacz server.properties whitelist.json ops.json banned-ips.json banned-players.json; do
  [[ ! -e $path ]] || paths+=("$path")
done
for path in "${paths[@]}"; do
  if [[ "$backup_dir/" == "$server_root/$path/"* ]]; then
    printf 'Папка резервных копий находится внутри архивируемого каталога %s.\n' "$path" >&2
    exit 1
  fi
done

stamp=$(date -u +%Y%m%dT%H%M%SZ)
partial=$(mktemp -- "$backup_dir/.cfa-$stamp-XXXXXXXX.tar.gz")
filename=${partial##*/.}
trap 'rm -f -- "$partial"' EXIT
tar -czf "$partial" -- "${paths[@]}"
mv -- "$partial" "$backup_dir/$filename"
printf '%s\n' "$backup_dir/$filename"
