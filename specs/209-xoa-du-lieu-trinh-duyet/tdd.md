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

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.