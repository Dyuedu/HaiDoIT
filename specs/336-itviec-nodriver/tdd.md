# TDD Log: #336 ITviec nodriver

**Lệnh test**: `uv run --no-project --python 3.13 --with-requirements requirements-vps.txt --with pytest python -m pytest tests -q`

(Chạy trong `scraper/`, dùng requirements-vps.txt giống CI, không cài nodriver.)

## Đợt 1 — 2026-11-20: thêm nodriver path, sửa queue/export

### Danh sách hành vi cần test

1. `--playwright` chạy được `main()` Playwright (test observation cũ vẫn pass)
2. `queue_batch` lấy PENDING và FAILED dưới retry cap
3. `queue_batch` cho tin FAILED đủ 3 lần thử lại sau 7 ngày
4. `queue_batch` tôn trọng batch_size, PENDING trước FAILED
5. `export_jsonl` thay dòng thiếu mô tả thay vì ghi trùng
6. `export_jsonl` ghi nối khi không có dòng cần thay
7. Pipeline bọc itviec trong xvfb-run khi không có DISPLAY (sửa parametrize)

### RED

```
6 failed, 89 passed, 9 skipped in 7.05s

FAILED tests/test_observations.py::test_itviec_playwright_flag_runs_the_playwright_walk
  → AttributeError: unrecognized arguments: --playwright (main() chưa khai báo cờ)
FAILED tests/test_itviec_queue.py::test_queue_takes_pending_and_failed_under_the_retry_cap
  → AttributeError: module 'crawlers.itviec' has no attribute 'queue_batch'
FAILED tests/test_itviec_queue.py::test_exhausted_failed_job_waits_then_gets_a_fresh_try
  → AttributeError: module 'crawlers.itviec' has no attribute 'queue_batch'
FAILED tests/test_itviec_queue.py::test_queue_respects_the_batch_size_pending_first
  → AttributeError: module 'crawlers.itviec' has no attribute 'queue_batch'
FAILED tests/test_itviec_queue.py::test_export_replaces_a_row_without_description_instead_of_duplicating
  → AttributeError: module 'crawlers.itviec' has no attribute 'export_jsonl'
FAILED tests/test_itviec_queue.py::test_export_appends_only_when_nothing_is_replaced
  → AttributeError: module 'crawlers.itviec' has no attribute 'export_jsonl'
```

### GREEN

Sửa: thêm `--playwright` vào parser `main()`, đưa `queue_batch()` và
`export_jsonl()` ra cấp module, `_nodriver_main` gọi chúng, xóa bản lồng cũ.

```
95 passed, 9 skipped in 6.10s
```

## Đợt (2026-12-04): data lake của #362, #363

Lý do: `pipeline.py` có action `bronze` (chạy trong `all` sau ingest, hỏng không dừng lượt). Cấu hình nguồn itviec không đổi. Không đổi hành vi hay AC của issue này, nên không có RED mới.

- GREEN: `cd scraper && python -m pytest tests -q` → 106 passed, 9 skipped.

## Đợt 2026-12-10 (#398)

Lý do: #398 sửa `haido_core/crawl/itviec.py`: `start` dùng `clear_profile` và `start_with_retry` (Chrome chậm thì thử lại tối đa 3 lần), crawl có `error` thì thoát 1. AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/398-chrome-khoi-dong-cham/tdd.md`. GREEN: `scraper: pytest tests` → 124 passed, 9 skipped.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
