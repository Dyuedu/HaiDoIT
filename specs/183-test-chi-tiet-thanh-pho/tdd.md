# TDD: test màn chi tiết thành phố theo AC của #116 (#183)

Đợt test này viết cùng #182, chung nhánh. Lệnh, danh sách hành vi, RED, GREEN và ba mutant ở `specs/182-man-chi-tiet-thanh-pho/tdd.md`.

Lệnh riêng của #183:

```text
cd web && npx vitest run tests/fr34-city-detail-view.test.ts tests/fr34-city-detail-screen.test.tsx
```

## RED

Chạy 2026-12-04, trước khi có code của #182: file view không import được; 16 test của file screen đỏ (chưa có nút "Xem chi tiết ..."). Chi tiết ở `tdd.md` của #182.

## GREEN

Sau khi có code của #182: 27 test của hai file passed (11 view, 16 screen); cả bộ `npx vitest run` → 46 file, 594 passed. Ba mutant đều bị bắt.

Tên test: mọi test mang `AC<số> FR-<số>` (FR-34, FR-33, FR-18); bảng AC → test ở `spec.md`.
