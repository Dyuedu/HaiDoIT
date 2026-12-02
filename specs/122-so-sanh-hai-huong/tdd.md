# TDD: #122 (#220–#224)

**Lệnh test**:

```
cd web && npx vitest run tests/advisor-compare-share.test.tsx
```

## Danh sách hành vi

1. Câu N/M theo số của API, tô kỹ năng mang sang được.
2. Số tin entry-level theo `entry_cell_id`.
3. Đổi vai trò dưới 1 giây, không gọi lại API.
4. Chưa có kỹ năng: mời sang #120, không hiện phần trùng.
5. Không có chữ đánh giá hay phần trăm.

## Đợt trước (commit `f441f45`, 2026-12-02)

Commit không ghi RED/GREEN.

## RED — Đợt 1 (2026-12-02)

5 test mới đều fail: không tìm thấy `data-testid="compare-target"` (4 test: khung cũ không có, câu đếm và số tin cũ khác), không có link "Chọn kỹ năng đã có" (1 test).

## GREEN — Đợt 1 (2026-12-02)

- Lệnh trên: pass. 2 test cũ đổi theo câu chữ mới có chủ đích ("Đánh dấu các kỹ năng bạn đã có", "kỹ năng trên lộ trình này bạn đã có").
- `cd web && npx vitest run`: **472 passed**; `tsc`, `eslint` sạch.
