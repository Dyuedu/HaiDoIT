# Feature Specification: Pipeline dữ liệu trên Airflow, GCS, BigQuery, dbt và Dataproc

**Feature Branch**: `gh-391-airflow-gcp`

**Created**: 2026-12-10

**Status**: Implemented, chờ merge. Đã chạy thật trên VPS và GCP từ 09/12 (bản thử ở `/opt/haidoit/de-lab`); sau merge chuyển sang `/opt/haidoit/airflow` do deploy quản lý. Đợt 2026-12-10 (#400): AC2 (Airflow tắt trong giờ crawl) chỉ còn đúng ở chế độ dự phòng `deploy/crontab.daily-sh.txt`; mặc định lượt đêm chạy bằng DAG `haido_crawl` và Airflow bật cả đêm (chủ dự án yêu cầu bước 2 ngày 10/12).

**Input**: Issue #391 (https://github.com/Dyuedu/HaiDoIT/issues/391). Cập nhật DEC-13 #361; thay data lake MinIO của #362.

## Bối cảnh

Chủ dự án chọn stack DE ngày 10/12/2026 sau một đợt chạy thử: Airflow 3 trên VPS điều phối, bronze đã redact lên GCS, BigQuery giữ raw và mart, dbt build và test mart, PySpark trên Dataproc Serverless gộp tin trùng chéo nguồn. `daily.sh` vẫn là nơi duy nhất crawl và redact. VPS 2 vCPU / 3,8 GB: lúc crawl còn khoảng 950 MB, Airflow rảnh khoảng 700 MB, nên Airflow tắt trong giờ crawl.

## Kịch bản (mỗi AC của #391 một kịch bản)

### AC1 — Bronze lên GCS và BigQuery sau mỗi lượt đêm, chạy lại cho cùng kết quả

1. **Given** `daily.sh` của snapshot D đã ghi dòng `xong` vào `daily-D.log`, **When** DAG `haido_daily` chạy, **Then** postings và listings đã redact của cả tám nguồn nằm ở `gs://haido-data-bronze/bronze/{postings,listings}/source=*/snapshot_id=D/` và trong `haido_raw.bronze_postings`, `haido_raw.bronze_listings`.
2. **Given** snapshot D đã nạp, **When** chạy lại DAG cho D, **Then** số dòng của D trong BigQuery không đổi (xóa rồi chèn phần của D trong một transaction).

### AC2 — Airflow tắt trong giờ crawl

> Từ #400: chỉ áp dụng khi cài `deploy/crontab.daily-sh.txt` (dự phòng). `deploy/crontab.txt` mặc định chạy lượt đêm bằng `haido_crawl`, xem `specs/400-crawl-tren-airflow/spec.md`.

1. **Given** cron của user deploy, **When** đến 01:50, **Then** `docker compose stop` tắt Airflow; **When** 02:05, **Then** `start-after-daily.sh` chờ `daily.lock` được nhả rồi `docker compose up -d`.
2. **Given** deploy chạy lúc Airflow đang tắt, **When** `vps-deploy.sh` xong, **Then** chỉ ghi tag image mới, không bật Airflow.

### AC3 — Mart và cảnh báo tụt nguồn

1. **Given** raw đã nạp, **When** `dbt build`, **Then** có `mart_active_postings_daily`, `mart_city_share_daily`, `mart_market_size_daily`, `mart_daily_coverage` và mọi test PASS.
2. **Given** ngày mới nhất có một nguồn tụt hơn 50% so với ngày trước (kể cả biến mất), **When** `dbt build`, **Then** test `source_drop_latest` đỏ và task `dbt_build` fail.

### AC4 — PySpark gộp cụm chéo nguồn

1. **Given** cùng một tin trên TopCV và ITviec (cùng công ty và chức danh sau chuẩn hóa), **When** job `dedupe.py` chạy, **Then** hai tin chung `cluster_id`, `n_sources = 2`.
2. **Given** cùng đầu vào, **When** so với `haido_core.domain.cluster.collapse_clusters`, **Then** các nhóm giống hệt.

### AC5 — Backfill

1. **Given** `data/seen` có các ngày từ 04/11, **When** trigger `haido_backfill` với start/end, **Then** mỗi ngày có listings trong BigQuery và mart có chuỗi ngày.

### AC6 — Image build trên Actions, deploy chép file

1. **Given** push lên main đụng `tools/data_platform/airflow/**`, **When** workflow Deploy chạy, **Then** image `ghcr.io/dyuedu/haidoit-airflow:sha-*` được build và VPS nhận DAG, dbt, Spark, `bronze.py`, `cluster.py` ở `/opt/haidoit/airflow`; không build gì trên VPS.

### AC7 — Gỡ MinIO

1. **Given** dữ liệu silo đã chép sang GCS, **When** deploy, **Then** `daily.sh` không còn bước `bronze`, `compose.scraper.yml` không còn `lake`/`lake-init`, container lake bị dừng.

### AC8 — Terraform state

1. **Given** hạ tầng `haido-data`, **When** `terraform plan`, **Then** state đọc từ `gs://haido-data-tfstate/haido-data` (có versioning) và báo No changes.

## Ngoài phạm vi

- App vẫn đọc Postgres; đưa mart về Postgres là việc riêng.
- Luật gộp cụm giữ nguyên khóa của #100 (khớp chính xác công ty + chức danh), chưa nới.
