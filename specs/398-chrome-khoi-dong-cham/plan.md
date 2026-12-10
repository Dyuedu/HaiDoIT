# Implementation Plan: #398

**Spec**: `specs/398-chrome-khoi-dong-cham/spec.md`

## File code

| File | Thay đổi |
|---|---|
| `haido_core/crawl/browser_start.py` | Mới: `clear_profile`, `start_with_retry`, `stop_unconnected`, `crawl_exit_code`. Không import nodriver |
| `haido_core/crawl/itviec.py` | `ITviecBrowserClient.start` dùng `clear_profile` + `start_with_retry`; `_run` trả `error`, `_nodriver_main` thoát `crawl_exit_code(error)` |
| `haido_core/crawl/topcv.py` | `TopCVBrowserClient.start` như trên; `main` trả `error`, `__main__` thoát `crawl_exit_code` |

`scraper/Dockerfile.browser` đã chép cả `haido_core/crawl` nên không đổi. `scraper/pipeline.py` và `deploy/daily.sh` không đổi: pipeline đã in FAILED khi mã khác 0 và không thoát vì crawl hỏng.

## File test

| File | Nội dung |
|---|---|
| `scraper/tests/test_gh398_chrome_khoi_dong.py` | 10 test: dọn profile, thử lại, cleanup async, dừng Chrome dở (kể cả không chịu SIGTERM), mã thoát, hai crawler dùng helper |

## Issue cũ đụng cùng file

- #336 (`specs/336-itviec-nodriver/`): `haido_core/crawl/itviec.py` (trước là `scraper/crawlers/itviec.py`). AC không đổi.
- #302 (`specs/302-topcv-tu-dong/`): `haido_core/crawl/topcv.py`; hành vi "xoá `Singleton*` trước khi mở Chrome" giữ nguyên, nay nằm trong `clear_profile`. AC không đổi.
