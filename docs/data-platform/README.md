# Data platform (#391, DEC-13 #361)

## Kiến trúc

| Tầng | Công cụ | Ở đâu |
|---|---|---|
| Thu thập | DAG `haido_crawl` gọi `deploy/daily.sh step` (crawl 8 nguồn, redact, ingest, kho) | VPS, Airflow 02:00 (#400); dự phòng: cron daily.sh |
| Điều phối | Airflow 3.4 (LocalExecutor, `parallelism=1`) | VPS `/opt/haidoit/airflow`, cổng 127.0.0.1:8085 |
| Data lake | GCS `haido-data-bronze` (Parquet, versioning) | `asia-southeast1` |
| Warehouse | BigQuery `haido_raw`, `haido_silver`, `haido_marts` | `asia-southeast1` |
| Biến đổi | dbt-bigquery (`tools/data_platform/airflow/dbt`) | chạy trong container Airflow |
| Xử lý phân tán | PySpark trên Dataproc Serverless (`spark/dedupe.py`) | GCP, Chủ nhật 05:00 |
| Hạ tầng | Terraform (`tools/data_platform/terraform`), state ở `gs://haido-data-tfstate` | máy người vận hành |

App vẫn đọc Postgres (schema `haido`). Chỉ dữ liệu đã redact rời VPS (AD-21).

## Lịch một đêm

```
01:45  cron: docker compose up -d (Airflow)       → chắc Airflow đang chạy
02:00  haido_crawl: guard → crawl_<8 nguồn> → redact_ingest → warehouse → beat_two → backup → done
       mỗi task: daily.sh step … → docker compose run qua socket của host (cùng image, .env, RAM)
02:00  haido_daily: wait_daily (chờ "xong" ở log ngày) → bronze_to_gcs → load_raw → dbt_build
```

Dự phòng (`deploy/crontab.daily-sh.txt`): 01:50 tắt Airflow, 02:00 `daily.sh`, 02:05 `start-after-daily.sh` bật lại; pause `haido_crawl`. Guard của `haido_crawl` bỏ qua cả lượt khi daily.sh đang chạy hoặc ngày đó đã xong, nên không crawl hai lần.

## DAG

![Airflow 3.4 DAGs Preview](airflow_preview.png)

| DAG | Việc | Lịch |
|---|---|---|
| `haido_crawl` | Crawl từng nguồn (thử lại 1 lần), redact, ingest, kho, nhịp hai, backup, ghi `xong`. Tạo ở trạng thái pause | 02:00 |
| `haido_daily` | Bronze của snapshot lên GCS, nạp BigQuery (xóa rồi chèn theo snapshot), `dbt build` | 02:00 (chạy khi Airflow bật lại) |
| `haido_backfill` | Nạp lại các ngày có trong `data/seen` (param start/end), mỗi ngày một task mapped | chạy tay |
| `haido_spark_dedupe` | Gửi batch PySpark lên Dataproc, nạp `haido_silver.posting_clusters`, `dbt build` | Chủ nhật 05:00 |

## Vận hành

- **Xem giao diện:** `ssh -N -L 8085:127.0.0.1:8085 haidoit` rồi mở http://localhost:8085 (chế độ dự phòng: không vào được từ 01:50 tới hết crawl).
- **Chạy lại một nguồn:** trong UI, Clear task `crawl_<nguồn>` của lượt đó (thêm `redact_ingest` và các task sau để ingest lại).
- **Thử đường ống ban ngày:** trigger `haido_crawl` với `{"snapshot": "2099-01-01", "dry_run": true}`, rồi xoá `/opt/haidoit/logs/daily-2099-01-01.log`.
- **RAM:** log mỗi bước crawl có dòng `RAM: MemAvailable thap nhat <MB>`.
- **Chuyển chế độ:** Airflow → `crontab /opt/haidoit/deploy/crontab.txt` + unpause `haido_crawl`; dự phòng → `crontab /opt/haidoit/deploy/crontab.daily-sh.txt` + pause `haido_crawl`.
- **Socket docker:** scheduler mount `/var/run/docker.sock` (quyền ngang root trên host), nhóm `DOCKER_GID` do deploy ghi vào `.env`. Chỉ mở UI qua SSH tunnel.
- **Chạy lại một ngày:** trong UI, trigger `haido_daily` với `{"snapshot": "YYYY-MM-DD"}`; dữ liệu của ngày đó được thay, không nhân đôi.
- **Log cron:** `/opt/haidoit/logs/airflow-cron.log`. Log task: UI hoặc `/opt/haidoit/airflow/logs`.
- **Cảnh báo:** đặt `HAIDO_ALERT_WEBHOOK=<webhook Discord/Slack>` trong `/opt/haidoit/airflow/.env` rồi `docker compose up -d`; mọi task lỗi gửi một dòng.
- **Key GCP:** `/opt/haidoit/airflow/secrets/gcp-pipeline.json` (SA `haido-pipeline`, chmod 600, chủ là user deploy). Xoay key: `gcloud iam service-accounts keys create` → chép đè → xóa key cũ bằng `gcloud iam service-accounts keys delete`.
- **Terraform:** `terraform -chdir=tools/data_platform/terraform init` rồi `plan -var-file=<tfvars riêng>` với `GOOGLE_BILLING_PROJECT=haido-data USER_PROJECT_OVERRIDE=true` (API budget cần quota project).
- **Đĩa VPS:** không build image trên VPS; deploy giữ 2 tag mỗi image.

## Cài lần đầu trên VPS

1. `mkdir -p /opt/haidoit/airflow/{secrets,logs}`, `chmod 700 secrets`, chép key vào `secrets/gcp-pipeline.json` (chmod 600).
2. `.env`: `AIRFLOW_JWT_SECRET=<openssl rand -hex 32>`, `AIRFLOW_UID=$(id -u)`, `AIRFLOW_IMAGE_TAG=sha-<commit>`.
3. Deploy chép code và ghi `DOCKER_GID`; `docker compose up -d`; `crontab /opt/haidoit/deploy/crontab.txt`; unpause `haido_crawl` sau khi dry run xanh.
