# Tasks: Bronze giữ được file raw bị ghi lại

**Input**: `specs/384-bronze-file-ghi-lai/`

- [x] T001 Test: file ghi lại ngắn hơn, cùng số dòng khác nội dung, đổi thứ tự, trùng dòng, part cũ của #363, `run` và `main` (`scraper/tests/test_bronze.py`)
- [x] T002 Chạy RED và ghi vào `tdd.md`
- [x] T003 `scraper/bronze.py`: `stored_hashes`, chọn dòng theo hash, `Result.skipped`, bỏ `truncated`, log `already N`
- [x] T004 GREEN: suite scraper và `tests/deploy/test_gh363_bronze_daily.py`
- [x] T005 Cập nhật `specs/363-bronze-parquet/`
- [ ] T006 Deploy lên VPS, xem log đêm đầu: mọi nguồn `written` hoặc `up_to_date`, không còn `BRONZE HONG`
