# Kiểm chứng #382 — 2026-12-08

Nhánh `feat/382-cloud-data-platform`, workspace `D:\FR_KS_FU_Java_03\HaiDoIT`. Đây là trạng thái kiểm chứng local, không phải báo cáo đã triển khai GCP/production.

## Đã chạy

| Kiểm tra | Kết quả |
|---|---|
| `pytest -c tools/data_platform/pytest.ini ... -m 'not spark'` với PostgreSQL thật | **26 passed**, 1 Spark test được chạy riêng |
| PySpark 4.0.1 trong official Docker image | **1 passed**, partitions 1/3, duplicate events/content versions và quarantine |
| dbt DuckDB trên typed inputs của domain | **6 models + 14 data tests**, build/docs thành công; làm hỏng reference khiến build thất bại đúng kỳ vọng |
| dbt BigQuery trong worker image đã hash-lock | Parse thành công với dbt-core 1.12.8 / dbt-bigquery 1.12.5; incremental MERGE đủ 7 khóa |
| Đối chiếu trực tiếp với legacy PostgreSQL steps | Cells, city shares, sources và skill rates khớp cùng đầu vào đóng băng |
| Publisher PostgreSQL | Replay no-op, conflict bị chặn, injected failure rollback cả snapshot; import baseline READ ONLY thành công |
| Airflow 3.4.0 image (đã gỡ ở đợt 2, xem dưới) | DAG Zalo 6 tasks; đủ 8 nguồn **27 daily tasks**, 2 replay tasks; retry/backoff/timezone hợp lệ |
| Worker / Airflow Docker images | Build và CLI/DAG smoke test thành công, chưa push/deploy |
| Terraform | `fmt -check`, `init -backend=false`, `validate` thành công; **chưa apply** |
| Ruff | Check và format check thành công |
| Architecture gates hiện có | **10/10 passed** |

JUnit của suite mới nằm trong `tools/data_platform/.local/verified-core.xml` (artifact local, không commit). Tests dùng database riêng `haido_platform_test`, không ghi production.

## Bài Spark thật, dữ liệu giả lập

Seed 382, 10.000 input rows, Spark local[2], 4 partitions. `spark-submit` exit 0:

- Silver facts: **9.000** event duy nhất.
- Extraction representatives: **806**.
- Membership: **9.000**, giữ ánh xạ toàn bộ event.
- Quarantine: **0** với bộ dữ liệu hợp lệ này.

Physical plan/log: `tools/data_platform/.local/release-spark.log`. Parquet: `tools/data_platform/.local/spark-lab/release-silver/`. Event logs: `tools/data_platform/.local/spark-lab/events/`. History UI đã xác nhận ứng dụng `haido-silver` ở http://localhost:18080, app `local-1796685766158`. Đây là bằng chứng chạy và tính đúng, chưa phải kết luận Spark nhanh hơn Python.

## Bộ kiểm thử sản phẩm hiện có

Windows + Git Bash + temp ngoài repo: **2.134 passed, 412 skipped, 2 failed**. Hai lỗi thuộc test dọn image Bash cũ (`test_gh262_don_tag_cu.py`), không sửa deployment script trong thay đổi này. Chạy hai file Bash liên quan trong Linux container: **18 passed**, gồm cả hai test lỗi trên Windows. Các test PostgreSQL của bộ sản phẩm bị skip vì không đặt URL test của bộ đó; suite publisher/parity mới chạy PostgreSQL thật riêng.

Các lần chạy ban đầu chọn WSL Bash không dùng được hoặc đặt temp dưới cây mà architecture gate quét/loại bỏ; đã đổi sang Git Bash và temp ngoài repo. Không sửa test cũ để che các lỗi môi trường.

## Còn phải kiểm chứng trên môi trường thật

- `google.auth.default()` xác nhận **chưa có ADC**, project chưa được cấu hình. Chưa load GCS/BigQuery thật, chưa submit serverless Spark, chưa đo cloud cost.
- VPS được kiểm tra chỉ đọc qua SSH: **2 CPU, 3.868 MB RAM, root disk 33 GB / còn khoảng 9,2 GB**; lúc crawl còn khoảng 950 MB trống. Vì vậy Airflow đã được gỡ, thay bằng cron VPS + GitHub Actions.
- Chưa cài `capture.sh` lên VPS, chưa chạy workflow "Data platform pipeline" trên GitHub (chưa có project/WIF), chưa thử "Re-run failed jobs" và replay với dịch vụ cloud thật.
- Chưa thu và đối chiếu từng nguồn thật, chưa đủ ba ngày cost pilot, ba snapshot mỗi nguồn hoặc bảy snapshot toàn warehouse; chưa đổi cron/publisher production.
- Chưa thực hiện production rollback, bootstrap dữ liệu production hay nghiệm thu API latency dưới tải mới.

Kafka chỉ có ADR và hợp đồng dự kiến theo phạm vi đã duyệt. Issue #382 và các issue DE cũ vẫn mở; không coi các AC kiến trúc cũ đã hoàn thành bằng kết quả local này.

## Đợt 2 — 2026-12-08: điều phối cho VPS 4 GB

| Kiểm tra | Kết quả |
|---|---|
| `pytest ... -m "not spark"` với PostgreSQL 17 (Docker, `alembic upgrade head`) | **37 passed**, gồm 11 test mới ở `test_orchestration.py` |
| Ruff check + format check `tools/data_platform` | Sạch |
| `bash -n tools/data_platform/vps/capture.sh` | OK |
| Workflow `data-platform-pipeline.yml` | Chỉ kiểm cấu trúc bằng test YAML; chưa chạy trên GitHub |
