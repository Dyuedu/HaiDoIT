# Red–Green

## RED 2026-12-06

pytest tests/steps/test_fr12_extract_budget.py: lỗi thu thập vì chưa có ledger.

## GREEN cục bộ 2026-12-07

Test PostgreSQL giữ chỗ cùng ledger, vượt giới hạn và ghi token đã qua. Cần cấu hình DSN ở VPS và chạy Claude thật; kiểm đủ bộ prompt injection của ba đường.
