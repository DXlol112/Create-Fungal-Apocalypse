#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"

if [[ ${1:-} != --scheduler ]]; then
  exec bash manage.sh backup "$@"
fi

last=$SECONDS
while tmux -L "$CFA_TMUX_SOCKET" has-session -t '=minecraft' 2>/dev/null; do
  if interval=$(python3 backup.py interval) && (( SECONDS - last >= interval )); then
    if bash manage.sh backup auto; then last=$SECONDS; fi
  fi
  sleep 10
done
