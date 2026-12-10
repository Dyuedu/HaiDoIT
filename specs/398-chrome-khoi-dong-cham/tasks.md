# Tasks: #398

Test đứng trước code.

- [x] T001 Test `scraper/tests/test_gh398_chrome_khoi_dong.py` (đỏ: chưa có `browser_start`)
- [x] T002 `haido_core/crawl/browser_start.py`; ITviec, TopCV dùng helper và thoát theo `crawl_exit_code`
- [x] T003 Thử trên VPS: `--cpus 0.35` lần 1 hỏng, lần 2 lên, không sót Chrome (đỏ trước khi chờ Chrome thoát: còn 11 tiến trình)
- [x] T004 Test thêm: cleanup ở lần cuối, cleanup async, chờ/kill Chrome dở (đỏ 4)
- [x] T005 `stop_unconnected` chờ tiến trình thoát; cleanup cả lần cuối
- [x] T006 Thử trên VPS `pipeline.py crawl --sources itviec,topcv` với `CHROME_PATH=/bin/false`: FAILED (exit 1), pipeline thoát 0
- [ ] T007 Sau merge: theo dõi lượt đêm đầu; ổn thì xoá `chrome_itviec_profile.bak-20261210`
