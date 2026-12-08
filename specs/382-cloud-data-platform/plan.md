# Implementation Plan: #382

**Branch**: feat/382-cloud-data-platform | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md)

## Summary
Thêm đường xử lý độc lập; không sửa cron, API hoặc exporter S3 cũ. User đã duyệt thay đổi DEC-13; không đánh dấu #364–366 hoàn thành bằng tiêu chí mới.

## Technical Context
Python 3.13 cho domain; runtime Spark/dbt riêng. VPS thật (đo 2026-12-08): 2 vCPU, 3,8 GB RAM, lúc crawl chỉ còn khoảng 950 MB trống, nên không chạy Airflow; điều phối bằng cron VPS (capture/export) + GitHub Actions (phần cloud). GCS Parquet, BigQuery, PostgreSQL serving. pytest, DuckDB/dbt offline, Spark local và integration GCP opt-in.

## Project Structure
- `tools/data_platform/`: contracts, bronze, cloud adapters, transforms, CLI, tests, dbt, Spark, Terraform và Docker.
- `tools/data_platform/runner.py` (mới): chạy một bước worker có retry và ghi output cho GitHub Actions; `plan_dates` giới hạn replay 31 ngày.
- `tools/data_platform/vps/capture.sh` (mới): cron VPS chạy worker `capture` + `export`.
- `tools/data_platform/capture.py`: thư mục dữ liệu crawler riêng theo batch.
- `tools/data_platform/cli.py`: `snapshot_manifests`, `manifests_until` chọn manifest theo đường dẫn.
- `tools/data_platform/worker.py`: action `manifests`, `read_evidence` (file hoặc gs://), `silver_history` (Spark opt-in).
- Xóa `tools/data_platform/airflow/` và `tests/airflow_container.py`.
- Test: `tools/data_platform/tests/test_orchestration.py`.
- `docs/data-platform/`: kiến trúc, Kafka, labs, runbook, cutover và cost pilot.
- `.github/workflows/data-platform.yml`: kiểm tra độc lập; sửa đường dẫn ruff, bỏ job Airflow.
- `.github/workflows/data-platform-pipeline.yml` (mới): plan → load (matrix manifest) → build → publish; replay matrix tuần tự.

## Implementation order
1. Test replay/conflict/quarantine/parity/cutover trước code.
2. Contract, immutable store, GCS/BQ, Python/Spark, dbt.
3. Điều phối, serving có transaction và cổng chuyển giao, IaC.
4. Kiểm thử, docs, ghi hạn chế và kết quả thật.
