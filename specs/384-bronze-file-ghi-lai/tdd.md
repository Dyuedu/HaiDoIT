# TDD: Bronze giữ được file raw bị ghi lại

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Môi trường như #363: Python 3.13, `scraper/requirements-vps.txt`, `pytest`, `duckdb` (venv tạm ngoài repo).

Lệnh:

```text
cd scraper && python -m pytest tests/test_bronze.py -q
uv run pytest -q tests/deploy/test_gh363_bronze_daily.py
```

## Các hành vi

1. File bị ghi lại ngắn hơn lake: ghi dòng mới, đếm dòng đã có, `line_no` theo file mới.
2. File cùng số dòng nhưng nội dung khác: ghi hết.
3. File dựng lại đổi thứ tự: chỉ ghi dòng chưa có.
4. Dòng trùng trong file: ghi một lần.
5. Part của bản #363 được tính là đã có.
6. `run`: nguồn ghi lại chỉ còn dòng cũ thì `up_to_date`, nguồn khác vẫn chạy.
7. `main`: file ngắn hơn vẫn thoát 0, log `already N`; thiếu lake thì thoát 1.

## RED (2026-12-08)

`cd scraper && python -m pytest tests/test_bronze.py -q` → **7 failed, 9 passed**. Năm test mới fail vì `Result` chưa có `skipped` và bản cũ vẫn dùng watermark đếm dòng; `run` trả `truncated` thay vì `up_to_date` cho Zalo; `main` thoát 1 và in "redacted file has fewer lines than the lake holds; nothing written", đúng dòng log trên VPS.

## GREEN (2026-12-08)

- `cd scraper && python -m pytest tests -q` → **113 passed, 9 skipped** (Python 3.13, pyarrow theo `requirements-vps.txt`).
- `uv run pytest -q tests/deploy/test_gh363_bronze_daily.py` → **3 passed**.
- Chưa chạy trên VPS; xem T006.

## Đợt 2026-12-10 (#391)

Lý do: `scraper/bronze.py` nhận endpoint `gs://` và import crawler muộn. Logic chọn dòng mới theo hash không đổi, nên không có RED mới cho hành vi của issue này; test mới cho GCS ở #391. GREEN: `scraper: pytest tests` → 114 passed, 9 skipped. RED/GREEN: `specs/391-airflow-gcp/tdd.md`, đợt 2026-12-10.
