# Red–Green

## RED 2026-12-06

pytest scraper/tests/test_gh88_core_crawl.py: lỗi thu thập vì haido_core.crawl chưa có base.

## GREEN cục bộ 2026-12-07

Các ca scraper đã qua 97 test với 9 ca cần DB nguồn được bỏ qua. Còn cần log quan sát trên VPS.

## GREEN trên prod 2026-12-10

Kiểm tra chỉ đọc trên VPS (`make_read_engine`), lý do: đóng #89 bằng bằng chứng prod.

- AC1: `write_jsonl` (`haido_core/crawl/base.py`) cho mọi dòng qua `scrub_with_log`; itviec, topcv gọi trực tiếp; Bronze chỉ đọc `data/redacted`. `scraper/redact.py` chỉ còn chuyển tiếp sang `haido_core`.
- AC2: quét 73 cột chữ của schema `haido` trên prod bằng chính `PATTERNS` của bộ che: 0 khớp. Chưa quét file trên đĩa và Bronze.
- AC3: log chỉ ghi `redacted before write: {loại: số lượng}`, không ghi giá trị.
