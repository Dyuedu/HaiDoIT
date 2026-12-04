#!/bin/sh
# Dựng data lake (#362): bucket haido-lake, policy haido-pipeline-rw, user của pipeline.
# Chạy lại bao nhiêu lần cũng được: không xóa gì, chỉ tạo hoặc gắn lại.
# Policy không có s3:DeleteObject: bronze ghi một lần, pipeline không xóa được (#363).
# Không in key.
set -eu

: "${MINIO_ROOT_USER:?thiếu trong lake.env}" "${MINIO_ROOT_PASSWORD:?thiếu trong lake.env}"
: "${HAIDO_LAKE_ACCESS_KEY:?thiếu trong lake.env}" "${HAIDO_LAKE_SECRET_KEY:?thiếu trong lake.env}"
BUCKET=haido-lake
POLICY=haido-pipeline-rw

export HOME=/tmp
mcli alias set lake http://lake:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >/dev/null
mcli mb --ignore-existing "lake/$BUCKET"
mcli admin policy create lake "$POLICY" /init/lake-policy.json
mcli admin user add lake "$HAIDO_LAKE_ACCESS_KEY" "$HAIDO_LAKE_SECRET_KEY" >/dev/null
mcli admin policy attach lake "$POLICY" --user "$HAIDO_LAKE_ACCESS_KEY"
echo "lake sẵn sàng: bucket $BUCKET, policy $POLICY"
