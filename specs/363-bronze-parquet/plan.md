# Implementation Plan: Bronze Parquet

**Branch**: `feat/362-363-minio-bronze` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Module mới `scraper/bronze.py`: đọc `data/redacted/*.jsonl` và `data/seen/<snapshot>/*.json`, ghi Parquet lên lake qua `pyarrow.fs`. Hàm nhận một `FileSystem` và một gốc, nên test dùng `LocalFileSystem` trên thư mục tạm, còn production dùng `S3FileSystem`. `pipeline.py bronze` gọi nó. `daily.sh` chạy bước này sau ingest, và hỏng thì không làm hỏng nhịp một.

## Technical Context

**Language/Version**: Python 3.13 (image scraper)

**Primary Dependencies**: `pyarrow` (thêm vào `requirements-vps.txt`). `duckdb` chỉ dùng trong test (CI cài thêm).

**Testing**: `cd scraper && python -m pytest tests/test_bronze.py -q`; `uv run pytest -q tests/deploy/test_gh363_bronze_daily.py`.

**Constraints**: AD-15 (snapshot theo giờ Asia/Ho_Chi_Minh), AD-21 (chỉ dữ liệu đã redact rời khỏi máy).

## Project Structure

```text
scraper/bronze.py                       # mới; #384 đổi cách chọn dòng mới
scraper/pipeline.py                     # action bronze
scraper/requirements-vps.txt            # pyarrow
scraper/tests/test_bronze.py            # mới
deploy/daily.sh                         # chạy bronze sau ingest, không đụng BEAT_ONE
deploy/.env.example                     # HAIDO_LAKE_*
tests/deploy/test_gh363_bronze_daily.py # mới
.github/workflows/ci.yml                # job scraper cài duckdb
```

## Cập nhật 2026-12-10 (#391)

- `scraper/bronze.py`: endpoint `gs://<bucket>` dùng `pyarrow.fs.GcsFileSystem`; `crawlers.base` chỉ import khi thiếu `--snapshot`.
- `deploy/daily.sh`: bỏ bước `run pipeline.py bronze`.
- `tests/deploy/test_gh363_bronze_daily.py`: bỏ hai test về bước bronze trong daily.sh; chỗ chạy bronze nay kiểm ở `tests/deploy/test_gh391_airflow.py`.
