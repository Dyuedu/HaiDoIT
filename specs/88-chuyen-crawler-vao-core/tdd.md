# Red–Green

## RED 2026-12-06

pytest scraper/tests/test_gh88_core_crawl.py: lỗi thu thập vì haido_core.crawl chưa có base.

## GREEN cục bộ 2026-12-07

Các ca scraper đã qua 97 test với 9 ca cần DB nguồn được bỏ qua. Còn cần log quan sát trên VPS.

## RED và GREEN bàn giao image 2026-12-07

Kiểm thử deploy thiếu hai image trong matrix trước khi sửa (1 fail, 1 pass). Sau khi sửa, workflow kéo hai image cùng SHA và chỉ đổi tag crawler khi đã qua health check.
