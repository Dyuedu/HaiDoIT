#!/usr/bin/env bash
# Hai nhip cua spine. Nhip mot khong duoc phu thuoc API key hay ket qua nhip hai:
# job_observations phai co hang moi moi ngay. Nhip hai hong thi mai chay lai.
#
# Hai cach chay (#400):
#   daily.sh                     luot day du: cron cu (deploy/crontab.daily-sh.txt), phuong an du phong
#   daily.sh step <buoc> [nguon] mot buoc cho DAG haido_crawl cua Airflow, moi task mot buoc
#     buoc: guard | crawl <nguon> | redact-ingest | warehouse | beat-two | backup | done
#     guard thoat 99 (Airflow bo qua ca luot) khi daily.sh dang chay hoac snapshot da xong.
#   HAIDO_NIGHTLY_DRY_RUN=1: chi chay `true` trong tung image, de thu duong ong ma khong crawl.
set -uo pipefail

cd "$(dirname "$0")"
# Mui gio tuong minh: VPS dang o Europe/London, nhung AD-15 dinh nghia
# snapshot_id la YYYY-MM-DD theo Asia/Ho_Chi_Minh. Airflow truyen HAIDO_SNAPSHOT.
SNAPSHOT="${HAIDO_SNAPSHOT:-$(TZ=Asia/Ho_Chi_Minh date +%F)}"
LOG_DIR="${LOG_DIR:-/opt/haidoit/logs}"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/daily-$SNAPSHOT.log"
LOCK="$LOG_DIR/daily.lock"
DRY_RUN="${HAIDO_NIGHTLY_DRY_RUN:-0}"
API_SOURCES=" zalo itnavi careerlink vietnamworks topdev "
BROWSER_SOURCES=" momo itviec topcv "

# Dùng hình ảnh đã được kéo trước và chỉ đổi tag sau khi bản deploy mới khỏe.
if [ -s .scraper-tag ]; then
  SCRAPER_TAG="$(tr -d '[:space:]' < .scraper-tag)"
  export HAIDO_SCRAPER_IMAGE="ghcr.io/dyuedu/haidoit-scraper:$SCRAPER_TAG"
  export HAIDO_SCRAPER_BROWSER_IMAGE="ghcr.io/dyuedu/haidoit-scraper-browser:$SCRAPER_TAG"
fi

# compose_run <service> <args...>; dry run thay lenh bang `true` trong cung image.
compose_run() {
  local svc="$1"; shift
  if [ "$DRY_RUN" = 1 ]; then
    docker compose -f compose.scraper.yml run --rm --entrypoint true "$svc"
  else
    docker compose -f compose.scraper.yml run --rm -e HAIDO_SNAPSHOT="$SNAPSHOT" "$svc" "$@"
  fi
}
run() { compose_run scraper "$@"; }
run_browser() { compose_run scraper-browser "$@"; }
# Image kho do workflow deploy build va keo ve; vps-deploy.sh ghi tag cua ban da deploy
# vao .warehouse-tag (#273). Thieu file thi chi buoc kho hong, nhip mot van chay.
run_warehouse() {
  local tag
  tag="$(tr -d '[:space:]' < .warehouse-tag 2>/dev/null || true)"
  if [ -z "$tag" ]; then
    echo "chua co .warehouse-tag: chua deploy image kho nao"
    return 1
  fi
  echo "image kho: $tag"
  if [ "$DRY_RUN" = 1 ]; then
    HAIDO_WAREHOUSE_TAG="$tag" docker compose -f compose.scraper.yml run --rm --entrypoint true warehouse
  else
    HAIDO_WAREHOUSE_TAG="$tag" docker compose -f compose.scraper.yml run --rm warehouse "$SNAPSHOT"
  fi
}

# Do RAM trong luc chay mot lenh (#400): in MemAvailable thap nhat cua may.
mem_watch() {
  local samples watcher rc
  samples="$(mktemp)"
  ( while :; do awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo >> "$samples" 2>/dev/null; sleep 5; done ) &
  watcher=$!
  "$@"
  rc=$?
  kill "$watcher" 2>/dev/null
  wait "$watcher" 2>/dev/null
  echo "RAM: MemAvailable thap nhat $(sort -n "$samples" | head -1) MB trong luc: $*"
  rm -f "$samples"
  return "$rc"
}

run_backup() {
  if [ ! -f ./backup.env ]; then
    echo "chua co backup.env, bo qua backup"
    return 0
  fi
  (
    set -a
    . ./backup.env
    set +a
    python3 ./backup.py run --category warehouse --day "$SNAPSHOT"
    backup_status=$?
    if [ "${HAIDO_BACKUP_EVAL:-0}" = "1" ]; then
      python3 ./backup.py run --category eval || backup_status=$?
    fi
    exit "$backup_status"
  )
}

# Mot buoc cua haido_crawl. Ma thoat: 0 xong, 1 hong, 2 sai tham so, 99 bo qua ca luot.
step() {
  case "${1:-}" in
    guard)
      if ! flock -n 9; then
        echo "daily.sh dang chay, bo qua luot Airflow"
        return 99
      fi
      if [ -f "$LOG" ] && tail -n 1 "$LOG" | grep -q "xong"; then
        echo "snapshot $SNAPSHOT da xong, bo qua luot Airflow"
        return 99
      fi
      echo "=== $(date -Is) snapshot=$SNAPSHOT nhip mot (Airflow haido_crawl)"
      ;;
    crawl)
      local source="${2:-}"
      case "$API_SOURCES" in
        *" $source "*) mem_watch run pipeline.py crawl --strict --sources "$source"; return ;;
      esac
      case "$BROWSER_SOURCES" in
        *" $source "*) mem_watch run_browser pipeline.py crawl --strict --sources "$source"; return ;;
      esac
      echo "nguon khong biet: '$source'"
      return 2
      ;;
    redact-ingest)
      run pipeline.py redact && run pipeline.py ingest
      ;;
    warehouse)
      echo "=== $(date -Is) kho ingest+lifecycle+aggregate+publish snapshot=$SNAPSHOT"
      run_warehouse
      ;;
    beat-two)
      echo "=== $(date -Is) nhip hai"
      run pipeline.py dedupe && run pipeline.py process
      ;;
    backup)
      run_backup
      ;;
    done)
      echo "=== $(date -Is) xong"
      ;;
    *)
      echo "buoc khong biet: '${1:-}'"
      return 2
      ;;
  esac
}

exec 9>"$LOCK"

if [ "${1:-}" = step ]; then
  shift
  # Giu khoa trong luc buoc chay: daily.sh khong chen vao, deploy khong tao lai scheduler.
  if [ "${1:-}" != guard ] && ! flock -w 600 9; then
    echo "khong lay duoc daily.lock sau 10 phut"
    exit 1
  fi
  # In ra stdout (log task Airflow) va ghi them vao log ngay, de haido_daily doc dong "xong".
  step "$@" 2>&1 | tee -a "$LOG"
  exit "${PIPESTATUS[0]}"
fi

flock -n 9 || { echo "$(date -Is) luot truoc chua xong, bo qua" >> "$LOG"; exit 0; }

# Giu 30 ngay log, dia chi co 33 GB
find "$LOG_DIR" -name 'daily-*.log' -mtime +30 -delete

BEAT_ONE=0
{
  echo "=== $(date -Is) snapshot=$SNAPSHOT nhip mot"
  run pipeline.py crawl --sources zalo,itnavi,careerlink,vietnamworks,topdev
  mem_watch run_browser pipeline.py crawl --sources momo,itviec,topcv
  run pipeline.py redact && run pipeline.py ingest
  BEAT_ONE=$?
  if [ "$BEAT_ONE" -eq 0 ]; then
    echo "=== $(date -Is) kho ingest+lifecycle+aggregate+publish snapshot=$SNAPSHOT"
    run_warehouse || {
      echo "KHO HONG: snapshot $SNAPSHOT"
      BEAT_ONE=1
    }
  else
    echo "NHIP MOT HONG, exit $BEAT_ONE: ngay nay co the mat quan sat"
  fi

  # Bronze len GCS do Airflow chay sau khi luot nay xong (#391), khong con o day.

  echo "=== $(date -Is) nhip hai"
  run pipeline.py dedupe && run pipeline.py process || echo "nhip hai hong, mai chay lai"
  run_backup || echo "BACKUP HONG: kiem tra lenh verify va log o tren"
  echo "=== $(date -Is) xong"
} >> "$LOG" 2>&1
exit "$BEAT_ONE"
