# Implementation Plan: MinIO chạy riêng trên VPS

**Branch**: `feat/362-363-minio-bronze` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Thêm hai service vào `compose.scraper.yml`: `lake` (Silo, chạy thường trú, không mở cổng) và `lake-init` (chạy một lần, idempotent: tạo bucket, policy, user pipeline). `vps-deploy.sh` bật lake khi VPS có `lake.env`. Workflow deploy chép thêm hai file của lake.

## Technical Context

**Image**: `pgsty/silo:RELEASE.2026-11-12T00-00-00Z@sha256:c20d112390b9a9ce8c11b8af95ad35bcaa62f4759663c09c936cd8d2b511f329` (có `sh`, `curl`, `mcli`).

**Testing**: `uv run pytest -q tests/deploy/test_gh362_lake.py`; chạy thật bằng `docker compose` trên máy local.

**Constraints**: VPS 2 core, 3.8 GB RAM; đĩa 33 GB, đã lên 94% ngày 2026-11-19. Giới hạn bộ nhớ của `lake` là 512M.

## Project Structure

```text
deploy/compose.scraper.yml        # thêm lake, lake-init, volume lake_data
deploy/lake-init.sh               # mới: bucket, policy, user; idempotent
deploy/lake-policy.json           # mới: Get/Put/List trên haido-lake, không Delete
deploy/lake.env.example           # mới: key root và key pipeline (giá trị giả)
deploy/.env.example               # thêm HAIDO_LAKE_* cho scraper
deploy/vps-deploy.sh              # start_lake khi có lake.env
.github/workflows/deploy.yml      # scp lake-init.sh, lake-policy.json
tests/deploy/test_gh362_lake.py   # mới
```

## Cập nhật 2026-12-10 (#391)

Lake MinIO đã gỡ: xóa `deploy/lake-init.sh`, `deploy/lake-policy.json`, `deploy/lake.env.example`, `tests/deploy/test_gh362_lake.py`; `compose.scraper.yml` bỏ `lake`, `lake-init`, `lake_data`; `deploy.yml` không chép file lake; `vps-deploy.sh` thay `start_lake` bằng `retire_lake`. Xem `specs/391-airflow-gcp/plan.md`.
