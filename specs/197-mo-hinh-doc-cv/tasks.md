# Công việc

- [ ] Viết test RED.
- [ ] Triển khai schema, xử lý và giao diện liên quan.
- [ ] Xác minh GREEN và staging.


## Đợt 2026-12-08

- [x] Test: phản hồi sai schema (không JSON, thừa khóa, sai kiểu) bị bỏ ở auto và llm.
- [x] Test: đường CV qua ngân sách của cổng (`reserve_usage` ném `BudgetExhausted`, transport giả, không ra mạng); route cố vấn 429.
- [x] Sửa: kiểm chữ model viết, dấu vết vocab/token.
- [ ] `haido_api/advisor_service.py` truyền token vào `ExtractTrace` (ngoài phạm vi đợt này).
