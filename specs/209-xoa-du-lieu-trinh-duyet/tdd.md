# TDD: #209

**Lệnh test**: `cd web && npx vitest run tests/advisor-compare-share.test.tsx tests/cv-gap-triage.test.tsx`

## Đợt trước (commit `f57a560`, 2026-12-02)

Commit không ghi RED/GREEN; test "xóa toàn bộ dữ liệu đã lưu trên trình duyệt (#209)" pass ở nghiệm thu 2026-12-02.

## RED — Đợt 1 (2026-12-02)

Test "xóa dữ liệu đã lưu thì xóa cả câu trả lời và danh sách bổ sung CV" trong `cv-gap-triage.test.tsx` fail cùng nhóm RED của #119 (chưa có nút trả lời mới).

## GREEN — Đợt 1 (2026-12-02)

Pass. `cd web && npx vitest run`: **472 passed**.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.
