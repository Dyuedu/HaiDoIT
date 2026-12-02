# TDD: #123 (#225–#229)

**Lệnh test**:

```
cd web && npx vitest run tests/advisor-compare-share.test.tsx
```

## Danh sách hành vi

1. Tick khi chưa trả lời không ghi đè; "Giữ" giữ nguyên.
2. "Dùng link" lưu cả tick trên bản chia sẻ.
3. Hồ sơ trống: nhận link, không hỏi.
4. Cùng tập khác thứ tự: không hỏi.

## Đợt trước (commit `f57a560`, 2026-12-02)

Commit không ghi RED/GREEN.

## RED — Đợt 1 (2026-12-02)

4 test mới đều fail:
- `expected ['sql', 'java'] to deeply equal ['git']`: tick khi chưa trả lời đã ghi đè hồ sơ (lỗi trái AC3).
- `expected ['sql'] to deeply equal ['sql', 'java']`: tick trên bản chia sẻ bị mất khi đồng ý.
- `expected [] to deeply equal ['sql', 'git']`: hồ sơ trống không nhận link.
- Banner vẫn hiện khi chỉ khác thứ tự.

## GREEN — Đợt 1 (2026-12-02)

- Lệnh trên: pass. Lần đầu `eslint` báo `react-hooks/set-state-in-effect` ở effect nhận link: chuyển vào callback tải bộ từ vựng.
- `cd web && npx vitest run`: **472 passed**; `tsc`, `eslint` sạch.
