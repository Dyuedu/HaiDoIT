#!/usr/bin/env bash
# Bật lại Airflow sau khi daily.sh nhả daily.lock (cron 02:05, #391). Airflow bị dừng lúc 01:50
# để lượt crawl có đủ RAM (VPS 3,8 GB). Chỉ giữ lock một khoảnh khắc nên không chặn daily.sh.
# `up -d` chứ không `start`: nếu đêm đó có deploy, container được tạo lại bằng image mới.
set -uo pipefail
LOCK=/opt/haidoit/logs/daily.lock
echo "$(date -Is) chờ daily.sh nhả lock"
if flock -w 21600 "$LOCK" true; then
  echo "$(date -Is) daily.sh xong, bật Airflow"
else
  echo "$(date -Is) chờ quá 6 giờ, vẫn bật Airflow (DAG tự chờ log 'xong')"
fi
cd "$(dirname "$0")" && docker compose up -d
