# Tasks: Bronze Parquet

**Input**: `specs/363-bronze-parquet/`

**Tests**: Viết trước theo `tdd.md`.

## Phase 1: Test

- [x] T001 Test postings: lượt đầu, watermark, chạy lại, part mới trong ngày, truncated, không đọc raw, trong `scraper/tests/test_bronze.py`
- [x] T002 Test listings: ghi, không ghi lại khi seen không đổi, part mới khi đổi
- [x] T003 Test DuckDB đếm theo hive partition; test filesystem S3 từ biến môi trường
- [x] T004 Test `daily.sh` chạy bronze sau ingest và không đổi `BEAT_ONE`, trong `tests/deploy/test_gh363_bronze_daily.py`

## Phase 2: Implementation

- [x] T005 `scraper/bronze.py`
- [x] T006 `scraper/pipeline.py` action `bronze`; `requirements-vps.txt`
- [x] T007 `deploy/daily.sh`, `deploy/.env.example`, `.github/workflows/ci.yml`

## Phase 3: Kiểm thật

- [x] T009 (#384, 2026-12-08) Chọn dòng mới theo hash nội dung; xem `specs/384-bronze-file-ghi-lai/tasks.md`
- [x] T008 Docker local: MinIO của #362, chạy bronze bằng key pipeline trên dữ liệu thật trong `scraper/data`, DuckDB đọc qua S3

## Cập nhật 2026-12-10 (#391)

- [x] Bronze ghi lên GCS qua Airflow, bỏ khỏi daily.sh (#391).
