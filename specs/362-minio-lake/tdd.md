# TDD: MinIO chạy riêng trên VPS

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Lệnh:

```text
uv run pytest -q tests/deploy/test_gh362_lake.py
```

## Các hành vi

1. `lake` ghim tag và digest; `lake`, `lake-init` không có `ports:`; `lake` có healthcheck và giới hạn bộ nhớ; dữ liệu ở volume có tên.
2. Chỉ `lake` và `lake-init` đọc `lake.env`.
3. Policy chỉ cho `haido-lake`, không có `s3:DeleteObject`, không có `*`.
4. `lake-init.sh` idempotent: không `rm`, không `--force`; tạo bucket bằng `--ignore-existing`.
5. `vps-deploy.sh` bỏ qua lake khi thiếu `lake.env`; workflow chép `lake-init.sh`, `lake-policy.json`.

## RED (2026-12-04)

- `uv run pytest -q tests/deploy/test_gh362_lake.py` → 8 failed, 1 passed. `KeyError: 'lake'` (chưa có service), `FileNotFoundError` cho `lake-policy.json`, `lake-init.sh`, `lake.env.example`, workflow chưa chép file lake, `start_lake: command not found`. Test pass là `test_gh362_chi_lake_doc_lake_env`: lúc chưa có `lake` thì không service nào đọc `lake.env`, nên đúng một cách rỗng; sau khi thêm service nó mới thật sự kiểm.

## GREEN (2026-12-04)

- `uv run pytest -q tests/deploy/test_gh362_lake.py` → 9 passed.
- `uv run pytest -q` → 1933 passed, 369 skipped. `uv run ruff check` hai file test mới → sạch.

## Kiểm thật bằng Docker trên máy local (2026-12-04)

Project compose tạm `haidolaketest`, bản sao `compose.scraper.yml`, `lake-init.sh`, `lake-policy.json`, `lake.env` sinh ngẫu nhiên.

- `up -d lake` → `healthy`; `ps` chỉ hiện `9000/tcp`, không có cổng nào map ra host.
- `run --rm lake-init` hai lần: cả hai lần tạo bucket, policy, gắn policy cho user, thoát 0. Lần đầu bản script nuốt lỗi của `policy attach`; vì attach chạy lại không lỗi nên đã bỏ phần nuốt lỗi.
- Bằng key pipeline: xóa một part → `Access Denied`; tạo bucket khác → `Access Denied`.
- `docker restart` container `lake` → part vẫn còn.
- RAM của `lake` ngay sau khi khởi động: 307.8 MiB / 512 MiB.
- Chưa làm: đo RAM và đĩa trên VPS (T007), làm khi deploy.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-10 (#391, gỡ lake)

Lý do: chủ dự án chọn GCS làm data lake (#391, DEC-13 #361 sửa ngày 10/12). Hành vi của issue này bị gỡ có chủ đích: `test_gh362_lake.py` xóa, thay bằng `test_gh391_airflow.py::test_compose_scraper_khong_con_lake` và `test_file_lake_da_xoa_va_workflow_khong_chep` (đỏ trước khi gỡ, xanh sau). RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
