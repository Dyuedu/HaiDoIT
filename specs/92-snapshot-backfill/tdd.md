# Red–Green

## RED 2026-12-06

pytest tests/steps/test_dat15_backfill.py: lỗi thu thập vì chưa có bộ nạp seed.

## GREEN cục bộ 2026-12-07

Test PostgreSQL kiểm nạp lặp, đánh dấu provenance và tách khỏi bảng snapshots đã qua. Cần nạp corpus đích có provenance đã duyệt.
