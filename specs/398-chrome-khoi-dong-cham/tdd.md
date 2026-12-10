# TDD: #398

## Lệnh test

- `cd scraper && uv run --no-project --python 3.12 --with-requirements requirements-vps.txt --with pytest --with duckdb --with tzdata python -m pytest -q tests`
- `uv run pytest -q`
- Thử trên VPS: image `haidoit-scraper-browser` đang chạy, gắn `haido_core/crawl/*.py` mới bằng volume chỉ đọc, profile chép sang `/tmp`.

## Hành vi

1. `clear_profile` xoá cache và `Singleton*`, giữ cookie, local storage, preferences; tạo thư mục nếu thiếu.
2. `start_with_retry` thử tối đa 3 lần, nghỉ 5 s rồi 15 s; gọi cleanup sau mỗi lần hỏng, kể cả lần cuối; chấp nhận cleanup async.
3. `stop_unconnected` chỉ dừng Browser chưa kết nối của đúng profile, chờ tiến trình thoát, quá hạn thì kill.
4. `crawl_exit_code`: có `error` thì 1, không thì 0; ITviec và TopCV thoát theo nó.

## Đợt 2026-12-10

### RED 1

`pytest -q tests/test_gh398_chrome_khoi_dong.py` → 1 error khi collect: `ImportError: cannot import name 'browser_start' from 'haido_core.crawl'`.

### GREEN 1

`browser_start.py` + sửa hai crawler → 7 passed.

### RED 2 (chạy thật trên VPS)

`--cpus 0.35`, profile ITviec cũ: 3 lần đều `FAIL`, sau khi script kết thúc còn 11 tiến trình Chrome. Nguyên nhân: `Browser.stop()` của nodriver chỉ gửi SIGTERM rồi trả về, và lần cuối không dọn. Thêm 3 test (cleanup cả lần cuối, cleanup async, chờ/kill Chrome không chịu SIGTERM) và sửa test lọc Browser cho `stop_unconnected` async → 4 failed, 6 passed.

### GREEN 2

`stop_unconnected` async, chờ `proc.wait()` 10 s rồi kill; `start_with_retry` gọi cleanup trước khi quyết định bỏ cuộc.

- `pytest -q tests/test_gh398_chrome_khoi_dong.py` → 10 passed; `scraper: pytest tests` → 124 passed, 9 skipped; `uv run pytest -q` → 3065 passed, 582 skipped (chạy trước khi thêm test đợt 2, không đụng test gốc); ruff sạch.
- VPS `--cpus 0.35`: lần 1 FAIL 3,2 s, nghỉ 5 s, lần 2 OK; `--cpus 0.45`: lần 1 OK; còn 0 tiến trình Chrome.
- VPS `pipeline.py crawl --sources itviec,topcv` với `CHROME_PATH=/bin/false`, thư mục data tạm: mỗi nguồn 3 lần thử, `[itviec] FAILED (exit 1)`, `[topcv] FAILED (exit 1)`, `CRAWL SUMMARY` ghi FAILED, `pipeline.py` thoát 0.

## Đợt 2026-12-10 (#400)

Lý do: #400 sửa file chung với issue này (`deploy/daily.sh` thêm chế độ `step` cho DAG `haido_crawl` và đo RAM, `scraper/pipeline.py` thêm `crawl --strict`, `deploy/vps-deploy.sh` ghi `DOCKER_GID` và không tạo lại Airflow giữa lượt đêm, `deploy.yml` chép hai file crontab). Lượt `daily.sh` đầy đủ giữ nguyên thứ tự và lệnh. Hành vi và AC của issue này không đổi, nên không có RED riêng; RED/GREEN ở `specs/400-crawl-tren-airflow/tdd.md`. GREEN: `uv run pytest -q tests/deploy` → 176 passed; `scraper: pytest tests` → 127 passed, 9 skipped.
