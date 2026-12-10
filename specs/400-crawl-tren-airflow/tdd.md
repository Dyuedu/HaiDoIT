# TDD: #400

## Lệnh test

- `uv run pytest -q tests/deploy`
- `cd scraper && uv run --no-project --python 3.12 --with-requirements requirements-vps.txt --with pytest --with duckdb --with tzdata python -m pytest -q tests`
- `uv run pytest -q`, `uv run ruff check .`
- Parse DAG trên VPS: `DagBag` trong container scheduler (Airflow 3.4.0).

## Hành vi

1. DAG: 8 task crawl theo thứ tự daily.sh, có thử lại; guard bỏ qua bằng mã 99; `none_skipped` cho các bước sau crawl; tạo ở trạng thái pause.
2. Scheduler có socket docker (chỉ scheduler), `group_add`, mount deploy/logs cùng đường dẫn; image có docker CLI và compose.
3. Cron mặc định không chạy daily.sh, không tắt Airflow; cron dự phòng giữ lịch cũ; workflow chép cả hai.
4. `daily.sh step crawl <nguồn>`: đúng service (API → `scraper`, trình duyệt → `scraper-browser`), `--strict`, in RAM, ghi log ngày; hỏng thì thoát khác 0; nguồn hoặc bước lạ thoát 2; guard 99 khi đã xong hoặc khoá bận; `done` ghi `xong`; `warehouse` đọc tag kho; dry run chỉ `--entrypoint true`; lượt đầy đủ vẫn bỏ qua khi khoá bận.
5. `deploy_airflow` ghi `DOCKER_GID`; khoá bận thì không `up -d`.
6. `pipeline.py crawl --strict` thoát 1 khi nguồn hỏng; không `--strict` giữ hành vi cũ.

## Đợt 2026-12-10

### RED

- `uv run pytest -q tests/deploy/test_gh400_haido_crawl.py` → 21 failed, 2 passed (chưa có DAG, compose/Dockerfile/cron/workflow chưa đổi, daily.sh chưa có `step` nên chạy cả lượt đầy đủ; 2 test đỗ sẵn là bước lạ thoát 2 và guard khi chưa có lượt nào — daily.sh cũ không nhận `step` nhưng vẫn thoát theo luồng cũ).
- `scraper: pytest tests/test_gh400_pipeline_strict.py` → 2 failed (`unrecognized arguments: --strict`), 1 passed.

### GREEN

- Sau `daily.sh step` và `--strict`: 14/23 và 3/3 xanh; còn đỏ phần DAG, compose, image, cron, workflow, deploy.
- Sau DAG, compose, Dockerfile, crontab, workflow, `vps-deploy.sh`: `uv run pytest -q tests/deploy` → 2 failed: `test_gh391_airflow.py::test_crontab_dung_truoc_crawl_va_bat_lai_sau` (lịch tắt/bật chuyển sang file dự phòng — cập nhật test của #391) và `test_deploy_airflow_dang_chay_thi_up_lai` (lỗi thật của bản đầu: thiếu thư mục log thì coi như khoá bận; sửa thành thiếu thư mục thì không bận).
- Sau sửa: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped; `uv run ruff check .` → sạch.
- Parse DAG bằng Airflow 3.4.0 trên VPS: `import_errors {}`, 15 task, `crawl_*` `retries=1`, `priority_weight` 8→1, `redact_ingest`/`beat_two`/`backup`/`done` `none_skipped`.

## Đợt 2026-12-10 (sau merge PR #401, chạy thật trên VPS)

- Deploy: image Airflow `sha-32b14c5`, `.env` có `DOCKER_GID=988`; trong scheduler `id` có nhóm 988, `docker` 29.9.3 client/server, Compose v5.8.1, `/opt/haidoit/logs` ghi được.
- Dry run `airflow dags test haido_crawl -c '{"snapshot": "2099-01-01", "dry_run": true}'` → DagRun `success` sau 73 s, 15 task xanh; mỗi bước tạo container `deploy-scraper-run-*`, `deploy-scraper-browser-run-*`, `deploy-warehouse-run-*` thật; log ngày có `RAM: MemAvailable thap nhat` 1.843–1.915 MB, `chua co backup.env, bo qua backup`, dòng cuối `xong`. Đã xoá log thử.
- Chuyển: `crontab /opt/haidoit/deploy/crontab.txt`, `airflow dags unpause haido_crawl`. Airflow lập ngay lượt `scheduled__2026-12-09T19:00:00+00:00` (snapshot 10/12, `catchup=False` vẫn chạy lượt gần nhất); guard in `snapshot 2026-12-10 da xong, bo qua luot Airflow` và bỏ qua cả lượt — đúng kịch bản AC4.2. Lượt kế: `2026-12-10T19:00:00+00:00` (02:00 ngày 11/12 giờ VN).
- Ghi chú: giờ trong các dòng `===` do bước Airflow ghi là UTC (container không đặt TZ); snapshot do DAG tính theo giờ VN nên không ảnh hưởng dữ liệu.
