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

## Đợt sửa nút sao chép (2026-12-02)

Lý do: người dùng báo "Sao chép link lộ trình" không hoạt động. Code gọi `navigator.clipboard?.writeText` rồi luôn báo đã chép, kể cả khi trình duyệt không có Clipboard API (http, IP LAN, trình duyệt nhúng Zalo/Facebook) hoặc từ chối ghi; lỗi bị nuốt. Thêm `web/lib/clipboard.ts` (`copyText`): thử Clipboard API, hỏng thì chép qua textarea ẩn và `execCommand("copy")`, cả hai hỏng thì trả `false`; màn hình khi đó hiện ô chữ chỉ đọc để tự chép, không báo "đã chép". Trạng thái "Đã sao chép link" gắn với đúng link đã chép: đổi vai trò, cấp hay kỹ năng thì nút trở về "Sao chép link lộ trình". AC1 của #225 không đổi.

- RED: `cd web && npx vitest run tests/copy-text.test.ts tests/advisor-compare-share.test.tsx`: **6 fail** (4 test `copyText` với stub luôn trả `true`; link chia sẻ vẫn báo "Đã sao chép link" khi không chép được; nút không trở về "Sao chép" sau khi đổi cấp). `npx vitest run tests/cv-gap-triage.test.tsx -t "không chép được"`: **1 fail** (vẫn báo "Đã sao chép").
- GREEN: `cd web && npx vitest run`: **554 passed (43 file)**; `tsc`, `eslint` sạch.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.