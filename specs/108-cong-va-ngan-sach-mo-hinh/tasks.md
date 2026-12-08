# Công việc

- [ ] Chạy RED của ledger ngày/tháng.
- [ ] Nối cổng đồng bộ và batch, chạy GREEN.
- [ ] Đo lượt gọi thật và cấu hình quyền ghi trên môi trường đích.

## Đợt 2026-12-08

- [x] Test AC1: quét AST chỗ dùng cổng; quét SDK mở rộng sang `scraper/` (cho phép `scraper/extract.py`).
- [x] Test AC3, AC4: bộ thử `cv_injection.json` và test số/từ cấm trên đường CV, chạy RED.
- [x] Test AC6: token từ cổng, dấu vết tin dán và CV, log không có chữ CV, chạy RED.
- [x] Sửa cổng, đường CV, dấu vết tin dán; sinh lại openapi và fixture web; chạy GREEN.
- [ ] Route tin dán trả 429 khi hết ngân sách (`haido_api/routes/posting.py`, ngoài phạm vi đợt này).
- [ ] `advisor_service` truyền token vào `ExtractTrace`; `posting_samples.py` thêm hai trường.
- [ ] Bật ledger ở prod (`HAIDO_EXTRACT_BUDGET_REQUIRED=1` và DSN trong `deploy/compose.prod.yml`).
