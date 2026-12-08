#!/usr/bin/env bash
# #382 VPS half: crawl, redact, freeze and export bronze for the enabled sources.
# Runs from cron after deploy/daily.sh (same daily.lock, so the two never overlap).
# Everything after export (BigQuery load, dbt, publish) runs in GitHub Actions:
# this VPS has 2 vCPU / 3.8 GB and keeps no scheduler resident.
#
#   15 4 * * * /opt/haidoit/de/capture.sh >> /opt/haidoit/logs/de-capture.log 2>&1
set -euo pipefail

ENV_FILE=${HAIDO_PLATFORM_ENV_FILE:-/opt/haidoit/de/platform.env}
# shellcheck disable=SC1090
set -a; . "$ENV_FILE"; set +a

: "${HAIDO_PLATFORM_IMAGE:?pin the worker image by commit SHA}"
: "${HAIDO_CAPTURE_ROOT:?absolute capture root}"
: "${HAIDO_UPLOADER_KEY_FILE:?uploader service account key (bronze create/read only)}"
case "$HAIDO_PLATFORM_IMAGE" in *:latest|*:latest@*) echo "pin HAIDO_PLATFORM_IMAGE" >&2; exit 2;; esac

SNAPSHOT=$(TZ=Asia/Ho_Chi_Minh date +%F)
BATCH_ID=${HAIDO_BATCH_ID:-vps-$(TZ=Asia/Ho_Chi_Minh date +%Y%m%d)}
LOCK_DIR=$(dirname "${HAIDO_DAILY_LOCK:-/opt/haidoit/logs/daily.lock}")

worker() {
  docker run --rm --memory=1g \
    --env-file "$ENV_FILE" \
    -e GOOGLE_APPLICATION_CREDENTIALS=/run/secrets/gcp.json \
    --mount "type=bind,source=$HAIDO_UPLOADER_KEY_FILE,target=/run/secrets/gcp.json,readonly" \
    --mount "type=bind,source=$HAIDO_CAPTURE_ROOT,target=$HAIDO_CAPTURE_ROOT" \
    --mount "type=bind,source=$LOCK_DIR,target=$LOCK_DIR" \
    --mount "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock" \
    "$HAIDO_PLATFORM_IMAGE" python -m tools.data_platform.worker "$@"
}

result() { sed -n 's/^HAIDO_RESULT=//p' | python3 -c 'import json,sys; print(json.load(sys.stdin)[sys.argv[1]])' "$1"; }

failed=0
IFS=',' read -r -a sources <<< "${HAIDO_ENABLED_SOURCES:-zalo}"
for source in "${sources[@]}"; do
  payload=$(printf '{"snapshot_id":"%s","batch_id":"%s","source":"%s"}' "$SNAPSHOT" "$BATCH_ID" "$source")
  echo "$(date -Is) capture $source $SNAPSHOT $BATCH_ID"
  if ! frozen=$(worker capture "$payload" | result frozen); then
    echo "$(date -Is) capture $source failed" >&2; failed=1; continue
  fi
  export_payload=$(printf '{"snapshot_id":"%s","batch_id":"%s","frozen":"%s"}' "$SNAPSHOT" "$BATCH_ID" "$frozen")
  if ! worker export "$export_payload" | result manifest; then
    echo "$(date -Is) export $source failed" >&2; failed=1
  fi
done
exit "$failed"
