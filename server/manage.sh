#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
server_root=$(pwd -P)

usage() {
  cat <<'HELP'
Использование: bash manage.sh <команда>

  start               Запустить сервер в tmux
  stop                Сохранить мир и остановить сервер
  restart             Остановить и запустить сервер заново
  status              Показать состояние запуска
  console             Открыть консоль tmux (выход: Ctrl+B, затем D)
  command <команда>   Выполнить одну команду в консоли Minecraft
  logs                Следить за logs/latest.log (выход: Ctrl+C)
  validate            Проверить обязательные моды
  validate-quests     Проверить книгу заданий
  backup              Сделать проверенную резервную копию
  backup list|status|enable|disable|reload|cleanup|logs
  backup verify|restore <имя ZIP>
  backup pre-update    Сделать копию перед обновлением
  help                Показать эту справку
HELP
}

action=${1:-help}
if [[ $action == help || $action == --help || $action == -h ]]; then
  usage
  exit 0
fi
shift

case "$action" in
  start|stop|restart|status|console|logs|validate|validate-quests|--backup-scheduler)
    if (( $# )); then usage >&2; exit 2; fi
    ;;
  backup) ;;
  command)
    if [[ ! $* =~ [^[:space:]] || $* =~ [[:cntrl:]] ]]; then
      printf 'Передайте одну строку команды Minecraft.\n' >&2
      exit 2
    fi
    ;;
  *) usage >&2; exit 2 ;;
esac

case "$action" in
  validate) exec python3 -m tests.validation.validate_mods --instance . --side server ;;
  validate-quests)
    args=()
    [[ ! -f local/cfa-quest-registry.json ]] || args+=(--registry local/cfa-quest-registry.json)
    exec python3 -m tests.validation.validate_quests --instance . "${args[@]}" ;;
esac

if ! command -v tmux >/dev/null; then
  printf 'Для управления сервером установите tmux.\n' >&2
  exit 1
fi

# Each installation has its own tmux server, even when managed by the same OS user.
server_key=$(printf '%s' "$server_root" | sha256sum)
mux=(tmux -f /dev/null -L "cfa-${server_key:0:16}")
session=minecraft
pane=$session:0.0
export CFA_TMUX_SOCKET="cfa-${server_key:0:16}"

backup_worker() {
  if running; then
    CFA_ONLINE=1 python3 backup.py "$@"
  else
    CFA_ONLINE=0 flock --exclusive --nonblock .cfa-runtime.lock python3 backup.py "$@"
  fi
}

start_scheduler() {
  if ! "${mux[@]}" has-session -t '=backups' 2>/dev/null; then
    "${mux[@]}" new-session -d -s backups -c "$server_root" -- bash "$server_root/manage.sh" --backup-scheduler 9>&-
  fi
}

running() {
  "${mux[@]}" has-session -t "=$session" 2>/dev/null
}

backup_scheduler() {
  local last=$SECONDS interval announced_at announced_interval=0
  while running; do
    if interval=$(python3 backup.py interval) && (( interval > 0 && SECONDS - last >= interval - 60 )); then
      if (( announced_interval != interval )); then
        if bash manage.sh command say 'Автоматический бэкап начнётся через 1 минуту.'; then
          announced_at=$SECONDS
          announced_interval=$interval
        fi
      elif (( SECONDS - announced_at >= 60 )); then
        bash manage.sh backup auto || true
        last=$SECONDS
        announced_interval=0
      fi
    else
      announced_interval=0
    fi
    sleep 10
  done
}

systemd_running() {
  local details
  command -v systemctl >/dev/null &&
    details=$(systemctl show -p WorkingDirectory -p ActiveState create-fungal-apocalypse.service 2>/dev/null) &&
    grep -Fxq "WorkingDirectory=$server_root" <<<"$details" &&
    grep -Eq '^ActiveState=(active|activating|deactivating|reloading)$' <<<"$details"
}

if [[ $action == start || $action == stop || $action == restart || $action == command || $action == backup ]]; then
  exec 9>.cfa-manager.lock
  if ! flock --exclusive --nonblock 9; then
    printf 'Уже выполняется другая команда управления сервером.\n' >&2
    exit 1
  fi
  if systemd_running; then
    printf 'Сервером управляет systemd. Для перехода на tmux: sudo systemctl disable --now create-fungal-apocalypse.service\n' >&2
    exit 1
  fi
fi

start_server() {
  if running; then
    printf 'Сервер уже запущен через tmux.\n'
    return
  fi

  local java_bin=${JAVA_BIN:-java}
  local bundled_java=${HOME:-}/.local/opt/cfa-java17/bin/java
  if [[ -z ${JAVA_BIN:-} && -x $bundled_java ]]; then
    java_bin=$bundled_java
  fi
  JAVA_BIN="$java_bin" bash start.sh --check
  if ! grep -Eq '^[[:space:]]*eula[[:space:]]*=[[:space:]]*true[[:space:]]*$' eula.txt 2>/dev/null; then
    printf 'Прочитайте Minecraft EULA и подтвердите её в eula.txt перед запуском.\n' >&2
    return 1
  fi
  if ! flock --exclusive --nonblock .cfa-runtime.lock true; then
    printf 'Сервер уже запущен другим способом или создаётся резервная копия.\n' >&2
    return 1
  fi

  backup_worker start
  "${mux[@]}" new-session -d -s "$session" -c "$server_root" \
    -e "JAVA_BIN=$java_bin" -- bash "$server_root/start.sh" --prechecked 9>&-
  start_scheduler
  printf 'Запуск начат. Сообщение Done появится в журналах после загрузки мира.\n'
}

send_command() {
  printf '%s' "$1" | "${mux[@]}" load-buffer -b cfa-command - \; \
    paste-buffer -d -b cfa-command -t "$pane" \; send-keys -t "$pane" Enter
}

stop_server() {
  if ! running; then
    printf 'Сервер tmux выключен.\n'
    return
  fi

  local timeout=${CFA_STOP_TIMEOUT:-180}
  if [[ ! $timeout =~ ^[1-9][0-9]{0,3}$ ]]; then
    printf 'CFA_STOP_TIMEOUT должен быть числом от 1 до 9999 секунд.\n' >&2
    return 2
  fi
  send_command stop
  local deadline=$((SECONDS + timeout))
  while running; do
    if (( SECONDS >= deadline )); then
      printf 'Сервер всё ещё останавливается. Проверьте консоль или журнал.\n' >&2
      return 1
    fi
    sleep 1
  done
  printf 'Сервер остановлен.\n'
  backup_worker "${1:-stop}"
}

case "$action" in
  start) start_server ;;
  stop) stop_server ;;
  restart) stop_server restart; start_server ;;
  --backup-scheduler) backup_scheduler ;;
  status)
    python3 backup.py status
    if "${mux[@]}" has-session -t '=backups' 2>/dev/null; then printf 'Планировщик работает.\n'; fi
    if running; then
      printf 'Сервер запущен через tmux. Готовность к входу показана в журналах.\n'
    elif systemd_running; then
      printf 'Сервером управляет служба systemd.\n'
    else
      printf 'Сессия сервера tmux отсутствует.\n'
      exit 1
    fi
    ;;
  console) exec env -u TMUX "${mux[@]}" attach-session -t "=$session" ;;
  command)
    if ! running; then printf 'Сервер tmux выключен.\n' >&2; exit 1; fi
    send_command "$*"
    ;;
  logs) exec tail -n 100 -F -- logs/latest.log ;;
  backup)
    if [[ ${1:-} == logs ]]; then exec tail -n 100 -F -- logs/cfa-backup.log; fi
    if [[ ${1:-} == auto ]] && ! running; then exit 0; fi
    backup_worker "$@"
    ;;
esac
