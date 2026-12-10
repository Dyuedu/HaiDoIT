#!/usr/bin/env bash
# Chạy trên VPS. deploy.yml gửi qua stdin của `ssh ... bash -se`: vài dòng gán biến
# (VPS_PATH, SHA, ACTOR, PULL_TOKEN), rồi nguyên nội dung file này.
# Để file riêng, không nhúng heredoc trong workflow: escape nháy qua heredoc từng làm
# bash trên VPS lỗi cú pháp (run 42851541091).
set -euo pipefail

WAREHOUSE_IMAGE=ghcr.io/dyuedu/haidoit-warehouse
# daily.sh đọc tag image kho đã deploy từ file này, cùng thư mục VPS_PATH.
WAREHOUSE_TAG_FILE=.warehouse-tag
SCRAPER_TAG_FILE=.scraper-tag
SCRAPER_IMAGE=ghcr.io/dyuedu/haidoit-scraper
SCRAPER_BROWSER_IMAGE=ghcr.io/dyuedu/haidoit-scraper-browser
# Airflow (#391): compose ở thư mục airflow cạnh VPS_PATH, tag đọc từ .env của thư mục đó.
AIRFLOW_IMAGE=ghcr.io/dyuedu/haidoit-airflow
APP_IMAGES="ghcr.io/dyuedu/haidoit-api ghcr.io/dyuedu/haidoit-web $WAREHOUSE_IMAGE $SCRAPER_IMAGE $SCRAPER_BROWSER_IMAGE $AIRFLOW_IMAGE"
# Mỗi lần deploy khỏe ghi một dòng tag vào đây. Thứ tự "mới nhất" lấy từ file này, không
# từ CreatedAt: image build lại được nên mọi tag cùng CreatedAt (2026-11-19).
DEPLOY_HISTORY=.deploy-history
# Số tag sha giữ lại mỗi image: bản vừa deploy và một bản trước để rollback.
# Mỗi bộ ba image khoảng 1,5 GB; đĩa 33 GB lên 94% ngày 2026-11-19.
KEEP_TAGS=2

# In KEEP_TAGS tag deploy gần nhất, không trùng, mới trước. Lịch sử chưa đủ thì không in
# gì, để prune_old_tags không xóa khi chưa biết bản rollback.
kept_tags() {
  local tags
  [ -f "$DEPLOY_HISTORY" ] || return 0
  tags=$(tr -d '\r' < "$DEPLOY_HISTORY" | grep '^sha-' | tac | awk '!seen[$0]++' | head -n "$KEEP_TAGS")
  [ "$(printf '%s\n' "$tags" | grep -c '^sha-')" -ge "$KEEP_TAGS" ] || return 0
  printf '%s\n' "$tags"
}

# Đọc tag từ stdin, in các tag sha-* không nằm trong các tag nêu ở tham số.
stale_tags() {
  local tag p kept
  while IFS= read -r tag; do
    tag=${tag%$'\r'}
    case "$tag" in sha-*) ;; *) continue ;; esac
    kept=0
    for p in "$@"; do
      [ "$tag" = "$p" ] && kept=1
    done
    [ "$kept" = 1 ] || printf '%s\n' "$tag"
  done
}

# Xóa tag sha của api, web, kho ngoài các bản deploy gần nhất. Image đang được container
# dùng thì rmi từ chối: bỏ qua.
prune_old_tags() {
  local repo tag kept
  kept=$(kept_tags)
  if [ -z "$kept" ]; then
    echo "lịch sử deploy chưa đủ $KEEP_TAGS bản, chưa dọn tag cũ"
    return 0
  fi
  for repo in $APP_IMAGES; do
    # shellcheck disable=SC2086  # kept là các tag sha-*, không có dấu cách
    docker images "$repo" --format '{{.Tag}}' | stale_tags $kept |
      while IFS= read -r tag; do
        docker rmi "$repo:$tag" >/dev/null || echo "không xóa được $repo:$tag"
      done
  done
  docker image prune -f
}

# Giá trị khóa $1 trong .env: bỏ CR cuối dòng và một cặp nháy bao ngoài.
env_value() {
  local line value
  line=$(grep -m1 "^$1=" .env || true)
  value=${line#*=}
  value=${value%$'\r'}
  case "$value" in
    \"*\") value=${value#\"}; value=${value%\"} ;;
    \'*\') value=${value#\'}; value=${value%\'} ;;
  esac
  printf '%s' "$value"
}

# Khóa Claude (#232): compose cấp chuỗi rỗng khi .env không đặt, nên API vẫn lên nhưng tin dán trả 503 read_unavailable. Chỉ cảnh báo,
# không chặn deploy. Không bao giờ in giá trị. Đặt khóa cũng bật các lần gọi tính phí của cố vấn CV (#350).
warn_if_no_claude_key() {
  if [ -z "$(env_value ANTHROPIC_API_KEY)" ]; then
    echo "CẢNH BÁO: ANTHROPIC_API_KEY trống trong .env, Soi tin sẽ trả 503 read_unavailable (cố vấn CV rơi về bộ dựng không dùng model)"
  fi
}

# URL kho: HAIDO_DATABASE_URL, không có thì suy từ DATABASE_URL của scraper. Không in ra log.
resolve_db_url() {
  local url base
  url=$(env_value HAIDO_DATABASE_URL)
  if [ -n "$url" ]; then
    printf '%s' "$url"
    return 0
  fi
  base=$(env_value DATABASE_URL)
  case "$base" in
    postgresql+psycopg://*) printf '%s' "$base" ;;
    postgresql://*) printf '%s' "postgresql+psycopg://${base#postgresql://}" ;;
    postgres://*) printf '%s' "postgresql+psycopg://${base#postgres://}" ;;
    *) echo "Không suy ra được URL kho" >&2; return 1 ;;
  esac
}

# Airflow (#391): ghi tag image mới vào .env của thư mục airflow. Đang chạy thì up lại bằng
# image mới. Đang tắt (cron tắt lúc 01:50 để lượt crawl đủ RAM) thì để nguyên:
# start-after-daily.sh bật lại bằng `docker compose up -d`, tức là bằng tag mới.
# Chưa có .env (VPS chưa cài Airflow) thì bỏ qua, deploy API và web vẫn chạy.
set_env_var() {
  local file="$1" key="$2" value="$3"
  if grep -q "^$key=" "$file"; then
    sed -i "s/^$key=.*/$key=$value/" "$file"
  else
    printf '%s=%s\n' "$key" "$value" >> "$file"
  fi
}

deploy_airflow() {
  local dir="$1" tag="$2"
  local env="$dir/.env"
  if [ ! -f "$env" ]; then
    echo "chưa có $env, bỏ qua Airflow (xem tools/data_platform/airflow)"
    return 0
  fi
  set_env_var "$env" AIRFLOW_IMAGE_TAG "$tag"
  # Scheduler gọi docker của host (#400): nhóm của socket.
  local sock="${DOCKER_SOCK:-/var/run/docker.sock}"
  if [ -e "$sock" ]; then
    set_env_var "$env" DOCKER_GID "$(stat -c %g "$sock")"
  fi
  if [ -n "$(cd "$dir" && docker compose ps -q airflow-scheduler)" ]; then
    # Đang có bước của lượt đêm (giữ daily.lock) thì không tạo lại scheduler giữa task;
    # image mới dùng từ lần up -d sau (cron 01:45 hoặc deploy kế tiếp).
    local logs="${LOG_DIR:-/opt/haidoit/logs}"
    if [ ! -d "$logs" ] || ( exec 9>"$logs/daily.lock" && flock -n 9 ); then
      (cd "$dir" && docker compose up -d)
    else
      echo "Lượt đêm đang chạy, chưa tạo lại Airflow; tag $tag dùng từ lần up -d sau"
    fi
  else
    echo "Airflow đang tắt, cron sẽ bật lại bằng image $tag"
  fi
}

# Data lake MinIO (#362) đã thay bằng GCS (#391): dừng container cũ nếu còn. Volume dữ liệu
# giữ nguyên, chỉ xóa tay sau khi đã chép sang GCS.
retire_lake() {
  docker ps -aq --filter label=com.docker.compose.project=deploy --filter label=com.docker.compose.service=lake \
    | xargs -r docker rm -f >/dev/null || true
}

main() {
  : "${VPS_PATH:?}" "${SHA:?}" "${ACTOR:?}"
  cd "$VPS_PATH"

  HAIDO_DATABASE_URL=$(resolve_db_url)
  export HAIDO_DATABASE_URL
  warn_if_no_claude_key

  if [ -z "${PULL_TOKEN:-}" ]; then
    echo "Thiếu token kéo image"
    exit 1
  fi
  printf '%s\n' "$PULL_TOKEN" | docker login ghcr.io -u "$ACTOR" --password-stdin
  unset PULL_TOKEN

  export IMAGE_TAG="sha-$SHA"
  docker compose -f compose.prod.yml pull
  # Image kho không phải service của compose.prod.yml: kéo riêng khi còn đăng nhập GHCR,
  # để cron đêm (không có token) chạy được bằng image có sẵn trên máy (#273).
  docker pull "$WAREHOUSE_IMAGE:$IMAGE_TAG"
  docker pull "$SCRAPER_IMAGE:$IMAGE_TAG"
  docker pull "$SCRAPER_BROWSER_IMAGE:$IMAGE_TAG"
  docker pull "$AIRFLOW_IMAGE:$IMAGE_TAG"
  docker logout ghcr.io
  docker compose -f compose.prod.yml run --rm --no-deps -T -e HAIDO_ALLOW_REMOTE_MIGRATION=1 api alembic upgrade head < /dev/null
  docker network inspect haido-edge >/dev/null 2>&1 || docker network create haido-edge
  docker compose -f compose.prod.yml up -d --remove-orphans
  docker compose -f compose.prod.yml ps
  retire_lake

  local i
  for i in $(seq 1 20); do
    if curl -fsS --max-time 10 http://127.0.0.1:8000/openapi.json >/dev/null \
      && curl -fsS --max-time 10 -o /dev/null http://127.0.0.1:3000; then
      echo "sống sau $i lần thử"
      # Chỉ trỏ lịch đêm sang image kho mới khi bản deploy này đã khỏe. Ghi qua file tạm
      # rồi mv, để daily.sh không bao giờ đọc phải file ghi dở.
      printf '%s\n' "$IMAGE_TAG" > "$WAREHOUSE_TAG_FILE.tmp"
      mv "$WAREHOUSE_TAG_FILE.tmp" "$WAREHOUSE_TAG_FILE"
      printf '%s\n' "$IMAGE_TAG" > "$SCRAPER_TAG_FILE.tmp"
      mv "$SCRAPER_TAG_FILE.tmp" "$SCRAPER_TAG_FILE"
      echo "lịch đêm dùng tag $IMAGE_TAG cho warehouse và hai image crawler"
      printf '%s\n' "$IMAGE_TAG" >> "$DEPLOY_HISTORY"
      deploy_airflow "$(dirname "$VPS_PATH")/airflow" "$IMAGE_TAG" || echo "AIRFLOW HỎNG: deploy API và web vẫn xong"
      # Dọn chỉ khi bản mới đã khỏe: deploy hỏng thì còn nguyên các tag để rollback.
      prune_old_tags || echo "dọn image cũ lỗi, deploy vẫn xong"
      return 0
    fi
    sleep 6
  done
  echo "không phản hồi sau 2 phút"
  exit 1
}

# Test nạp file với HAIDO_DEPLOY_LIB_ONLY=1 để gọi riêng từng hàm.
# main chạy ở dòng cuối, nên bash đã đọc hết script khỏi stdin trước khi lệnh docker nào chạy.
if [ "${HAIDO_DEPLOY_LIB_ONLY:-}" != 1 ]; then
  main
fi
