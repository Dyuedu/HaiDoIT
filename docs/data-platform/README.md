# Data platform (#391, DEC-13 #361)

## Kiến trúc

| Tầng | Công cụ | Ở đâu |
|---|---|---|
| Thu thập | `deploy/daily.sh` (crawl 8 nguồn, redact, ingest, kho) | VPS, cron 02:00 |
| Điều phối | Airflow 3.4 (LocalExecutor, `parallelism=1`) | VPS `/opt/haidoit/airflow`, cổng 127.0.0.1:8085 |
| Data lake | GCS `haido-data-bronze` (Parquet, versioning) | `asia-southeast1` |
| Warehouse | BigQuery `haido_raw`, `haido_silver`, `haido_marts` | `asia-southeast1` |
| Biến đổi | dbt-bigquery (`tools/data_platform/airflow/dbt`) | chạy trong container Airflow |
| Xử lý phân tán | PySpark trên Dataproc Serverless (`spark/dedupe.py`) | GCP, Chủ nhật 05:00 |
| Hạ tầng | Terraform (`tools/data_platform/terraform`), state ở `gs://haido-data-tfstate` | máy người vận hành |

App vẫn đọc Postgres (schema `haido`). Chỉ dữ liệu đã redact rời VPS (AD-21).

## Lịch một đêm

```
01:50  cron: docker compose stop (Airflow)       → trả ~700 MB RAM cho crawl
02:00  daily.sh                                   → crawl, redact, ingest, kho
02:05  start-after-daily.sh chờ daily.lock nhả    → docker compose up -d
       haido_daily: wait_daily → bronze_to_gcs → load_raw → dbt_build   (~2 phút)
```

## DAG

| DAG | Việc | Lịch |
|---|---|---|
| `haido_daily` | Bronze của snapshot lên GCS, nạp BigQuery (xóa rồi chèn theo snapshot), `dbt build` | 02:00 (chạy khi Airflow bật lại) |
| `haido_backfill` | Nạp lại các ngày có trong `data/seen` (param start/end), mỗi ngày một task mapped | chạy tay |
| `haido_spark_dedupe` | Gửi batch PySpark lên Dataproc, nạp `haido_silver.posting_clusters`, `dbt build` | Chủ nhật 05:00 |

## Vận hành

- **Xem giao diện:** `ssh -N -L 8085:127.0.0.1:8085 haidoit` rồi mở http://localhost:8085 (không vào được trong 01:50 → hết crawl).
- **Chạy lại một ngày:** trong UI, trigger `haido_daily` với `{"snapshot": "YYYY-MM-DD"}`; dữ liệu của ngày đó được thay, không nhân đôi.
- **Log cron:** `/opt/haidoit/logs/airflow-cron.log`. Log task: UI hoặc `/opt/haidoit/airflow/logs`.
- **Cảnh báo:** đặt `HAIDO_ALERT_WEBHOOK=<webhook Discord/Slack>` trong `/opt/haidoit/airflow/.env` rồi `docker compose up -d`; mọi task lỗi gửi một dòng.
- **Key GCP:** `/opt/haidoit/airflow/secrets/gcp-pipeline.json` (SA `haido-pipeline`, chmod 600, chủ là user deploy). Xoay key: `gcloud iam service-accounts keys create` → chép đè → xóa key cũ bằng `gcloud iam service-accounts keys delete`.
- **Terraform:** `terraform -chdir=tools/data_platform/terraform init` rồi `plan -var-file=<tfvars riêng>` với `GOOGLE_BILLING_PROJECT=haido-data USER_PROJECT_OVERRIDE=true` (API budget cần quota project).
- **Đĩa VPS:** không build image trên VPS; deploy giữ 2 tag mỗi image.

## Cài lần đầu trên VPS

1. `mkdir -p /opt/haidoit/airflow/{secrets,logs}`, `chmod 700 secrets`, chép key vào `secrets/gcp-pipeline.json` (chmod 600).
2. `.env`: `AIRFLOW_JWT_SECRET=<openssl rand -hex 32>`, `AIRFLOW_UID=$(id -u)`, `AIRFLOW_IMAGE_TAG=sha-<commit>`.
3. Deploy chép code; `docker compose up -d`; `crontab /opt/haidoit/deploy/crontab.txt`.
