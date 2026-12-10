# Implementation Plan: #391

**Spec**: `specs/391-airflow-gcp/spec.md`

## Kiến trúc

```
VPS: cron 02:00 daily.sh (crawl, redact, ingest, kho)      Airflow tắt 01:50 → bật khi daily.lock nhả
     Airflow haido_daily: wait_daily → bronze_to_gcs → load_raw → dbt_build
     Airflow haido_spark_dedupe (CN 05:00): upload → Dataproc batch → load_clusters → dbt_build
GCP: GCS haido-data-bronze / haido-data-artifacts; BigQuery haido_raw, haido_silver, haido_marts
```

## File code

| File | Thay đổi |
|---|---|
| `scraper/bronze.py` | Endpoint `gs://` dùng `pyarrow.fs.GcsFileSystem`; import crawler chỉ khi thiếu `--snapshot` |
| `tools/data_platform/airflow/Dockerfile` | Airflow 3.4.0 slim + driver Postgres + thư viện GCP; dbt ở venv riêng |
| `tools/data_platform/airflow/compose.yml` | api-server, scheduler, dag-processor, Postgres metadata; image GHCR; chỉ 127.0.0.1 |
| `tools/data_platform/airflow/start-after-daily.sh` | Chờ `daily.lock` rồi `up -d` |
| `tools/data_platform/airflow/dags/haido_lib.py` | Lệnh bronze, nạp BigQuery theo snapshot, `notify_failure` |
| `tools/data_platform/airflow/dags/haido_daily.py`, `haido_backfill.py`, `haido_spark_dedupe.py` | Ba DAG |
| `tools/data_platform/airflow/dbt/**` | 3 staging, 4 mart, test |
| `tools/data_platform/airflow/spark/dedupe.py` | Job PySpark |
| `tools/data_platform/terraform/main.tf` | Backend GCS, biến ngân sách, quyền đọc bucket, role Dataproc Worker |
| `.github/workflows/deploy.yml` | Build image airflow, chép thư mục airflow, bỏ file lake |
| `deploy/vps-deploy.sh` | Kéo và dọn image airflow, `deploy_airflow`, `retire_lake` thay `start_lake` |
| `deploy/daily.sh` | Bỏ bước bronze |
| `deploy/compose.scraper.yml` | Bỏ `lake`, `lake-init`, `lake_data` |
| `deploy/.env.example` | Bỏ `HAIDO_LAKE_*` |
| `deploy/crontab.txt` | Mới trong repo: daily.sh và hai dòng Airflow |
| `deploy/lake-init.sh`, `deploy/lake-policy.json`, `deploy/lake.env.example` | Xóa |
| `docs/data-platform/README.md` | Kiến trúc và vận hành |
| `deploy/README.md` | Bản đồ các file trong `deploy/`: file nào chạy ở đâu |

## File test

| File | Thay đổi |
|---|---|
| `tests/deploy/test_gh391_airflow.py` | Mới, 14 test |
| `scraper/tests/test_bronze.py` | Thêm test endpoint `gs://` |
| `tools/data_platform/airflow/spark/test_dedupe.py` | Mới, 4 test PySpark (chạy tay, CI chưa có pyspark) |
| `tests/deploy/test_gh363_bronze_daily.py` | Bỏ hai test bronze trong daily.sh |
| `tests/deploy/test_gh362_lake.py` | Xóa (lake đã gỡ) |
| `tests/deploy/test_gh262_don_tag_cu.py` | Thêm image airflow vào danh sách dọn tag |

## Đợt 2026-12-10 (#400)

`compose.yml` (scheduler: socket docker, `group_add`, mount deploy/logs), `Dockerfile` (docker CLI + compose), `deploy/crontab.txt` (mặc định Airflow) và `deploy/crontab.daily-sh.txt` (lịch của AC2), `vps-deploy.sh` (`DOCKER_GID`, không `up -d` khi `daily.lock` bận).
