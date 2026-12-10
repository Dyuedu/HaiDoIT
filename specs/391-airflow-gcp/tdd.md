# TDD: #391

## Lệnh test

- `cd scraper && python -m pytest tests -q` (môi trường `requirements-vps.txt`)
- `uv run pytest -q tests/deploy`
- `cd tools/data_platform/airflow/spark && uv run --with "pyspark==3.5.*" --with pytest python -m pytest -q test_dedupe.py` (cần Java 17)
- `dbt build` trong container Airflow trên VPS (test dữ liệu)

## Hành vi

1. `bronze.py` với `HAIDO_LAKE_ENDPOINT=gs://<bucket>` trả `GcsFileSystem` và bucket.
2. Job Spark: cùng tin trên hai nguồn vào một cụm; thiếu công ty thì đứng riêng; dùng bản mới nhất của tin; nhóm khớp `collapse_clusters`.
3. Deploy: không còn lake; build và chép Airflow; cron tắt/bật; `deploy_airflow` ghi tag, up khi đang chạy, không bật khi đang tắt; DAG có callback; bronze chỉ đọc redacted/seen.
4. dbt: test `source_drop_latest` đỏ khi nguồn tụt hơn 50% ở ngày mới nhất.

## Đợt 2026-12-09 (bản thử trên VPS)

- RED: `scraper: pytest tests/test_bronze.py` → 1 failed (`ArrowInvalid: Invalid S3 connection scheme 'gs'`), 16 passed (2 lỗi thiếu `tzdata` trên Windows là do môi trường, đã thêm `tzdata`).
- GREEN: 17 passed.
- RED: `spark/test_dedupe.py` → 4 failed (`NotImplementedError`).
- GREEN: 4 passed (PySpark 3.5 local, Java 17).
- Chạy thật: `haido_daily` snapshot 2026-12-09 xanh (8 nguồn, 8.832 dòng bronze); `haido_backfill` 04/11–08/12 xanh (35 ngày); `haido_spark_dedupe` xanh trên Dataproc (8.818 tin, 7.931 cụm, 60 cụm chéo nguồn); `dbt build` PASS=24.
- Kiểm `source_drop_latest`: cùng truy vấn với cặp ngày 08/11 → 09/11 trả TopCV 2.520 → 0, tức test sẽ đỏ.

## Đợt 2026-12-10 (đưa vào deploy, gỡ MinIO)

- RED: `uv run pytest -q tests/deploy/test_gh391_airflow.py` → 13 failed, 1 passed (chưa sửa deploy; test bronze chỉ đọc redacted/seen vốn đúng).
- GREEN: `uv run pytest -q tests/deploy` → 152 passed; `uv run pytest -q` → 2923 passed, 559 skipped; `uv run ruff check .` → sạch; `scraper: pytest tests` → 114 passed, 9 skipped; `spark/test_dedupe.py` → 4 passed.
- Terraform: state chuyển sang `gs://haido-data-tfstate/haido-data`; `terraform plan` → No changes.

## Đợt 2026-12-10 sáng (scheduler chạy trước api-server)

Lý do: lượt bật lại đầu tiên sau crawl (03:11), task `snapshot` của `haido_daily` lỗi `Could not reach the Execution API server ... timed out` vì scheduler xếp task khi api-server chưa sẵn sàng. Thêm healthcheck `/api/v2/monitor/health` cho `airflow-api` và cho scheduler chờ `service_healthy`.

- RED: `uv run pytest -q tests/deploy/test_gh391_airflow.py` → 1 failed (`test_scheduler_cho_api_server_khoe`), 14 passed.
- GREEN: `uv run pytest -q tests/deploy` → 153 passed. Lệnh healthcheck chạy trong container api trên VPS trả 200.

## Đợt 2026-12-10 (sau merge PR #392, chạy thật)

Không đổi code, chỉ ghi kết quả trên VPS.

- Deploy run 48397341606 xanh: 6 image build (có `haidoit-airflow`), file Airflow chép sang `/opt/haidoit/airflow`, `deploy_airflow` bỏ qua vì chưa có `.env`, `retire_lake` dừng container lake.
- Chuyển `de-lab` sang `/opt/haidoit/airflow`: chép `secrets/`, `logs/`, `.env` + `AIRFLOW_IMAGE_TAG=sha-f61e4d4…`; `docker compose up -d`: scheduler chờ api-server `Healthy` rồi mới chạy. Lịch sử DAG run còn nguyên (volume `haido-airflow_db`). Crontab cài từ `deploy/crontab.txt`.
- Lượt đêm 2026-12-10: ITviec trắng (`Failed to connect to browser`), `haido_daily` đỏ đúng ở `source_drop_latest` (PASS=23, ERROR=1): test bắt được nguồn tụt. Chạy lại ITviec với profile Chrome mới (profile cũ 481 MB cất ở `state/chrome_itviec_profile.bak-20261210`): 493 tin, `listing_complete=True`; ingest 4.506 observation. Trigger lại `haido_daily` cho 2026-12-10: 5/5 task xanh.
- Silo: 83 file Parquet (16.015.541 byte) chép sang `gs://haido-data-bronze/silo-archive/`, số file và byte khớp; sau đó xóa volume `deploy_lake_data`, `lake.env*`, `lake-init.sh`, `lake-policy.json` và dòng `HAIDO_LAKE_*` trong `.env` trên VPS.

## Đợt 2026-12-10 (#400)

Lý do: lượt đêm chuyển sang DAG `haido_crawl`; lịch tắt/bật Airflow của AC2 chuyển sang `deploy/crontab.daily-sh.txt`. Compose thêm socket docker và mount cho scheduler, Dockerfile thêm docker CLI, `deploy_airflow` ghi `DOCKER_GID` và không `up -d` khi `daily.lock` bận.

- RED: `uv run pytest -q tests/deploy` → `test_crontab_dung_truoc_crawl_va_bat_lai_sau` đỏ (`StopIteration`: `crontab.txt` không còn dòng stop), `test_deploy_airflow_dang_chay_thi_up_lai` đỏ (bản đầu coi thiếu thư mục log là khoá bận).
- GREEN: test crontab đọc file dự phòng; `deploy_airflow` coi thiếu thư mục log là không bận → `uv run pytest -q tests/deploy` → 176 passed.
