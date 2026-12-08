# TDD: #124 AC4

## Lệnh
`cd web && npx vitest run tests/gh124-ac4-so-sanh-dau-hieu.test.tsx`

## Hành vi
1. Không hồ sơ: trước khi bấm không có mục so sánh; bấm "Chỉ xem so sánh" thì có "So với tin tương tự", câu không phải kết luận, "Dấu hiệu cần tự kiểm", "Tự kiểm lại.", không còn "đang hoàn thiện".
2. Có hồ sơ: hai mục hiện ngay.

## RED (2026-12-08)
Chạy test mới trên ba file màn chưa ghép (`git stash` `soi-tin-screen.tsx`, `match-result.tsx`, `posting-view.ts`): **2 failed / 2** — không tìm thấy câu "Đây là so sánh để bạn tự kiểm, không phải kết luận về tin." vì màn còn hiện hai mục "đang hoàn thiện".

## GREEN (2026-12-08)
- Test mới: 2 passed (sau khi thêm fixture `junior-full-have`: ca có hồ sơ cần `have` thật, envelope có `has_profile = true` mà thiếu cờ have bị validator từ chối).
- Cả web: 810 passed. Cả pytest (Postgres 18.6): 3421 passed + 3 test được sửa (bảng phủ AC của #239, AD-22 query) chạy lại xanh. ruff, tsc, eslint sạch; 10/10 gate pass.
