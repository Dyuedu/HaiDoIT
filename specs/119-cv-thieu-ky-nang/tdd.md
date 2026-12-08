# TDD: #119 (#200–#202)

**Lệnh test**:

```
cd web && npx vitest run tests/cv-gap-triage.test.tsx tests/cv-plan-export.test.ts tests/advisor-compare-share.test.tsx tests/advisor-cv-roadmap.test.tsx
```

## Danh sách hành vi

1. Mọi kỹ năng thiếu có ba lựa chọn, chưa chọn sẵn.
2. Câu trả lời còn sau khi mở lại; đổi được.
3. Danh sách bổ sung CV còn ở lần mở sau; tải được kèm lộ trình.
4. Không giữ văn bản hay tên tệp CV.
5. Xóa dữ liệu xóa cả câu trả lời.
6. Tệp tải về đúng định dạng.

## Đợt trước (commit `bb066b0`, 2026-12-02)

Commit không ghi RED/GREEN.

## RED — Đợt 1 (2026-12-02)

`cv-gap-triage.test.tsx`: **5 fail / 5**. Lý do: chỉ 8 nhóm thay vì 10 (`slice(0, 8)`); không có nút "Đã biết, CV chưa ghi" (4 test). `cv-plan-export.test.ts`: không nạp được (`@/lib/cv-plan-export` chưa có).

## GREEN — Đợt 1 (2026-12-02)

- Lệnh trên: tất cả pass. Ba test cũ đổi theo câu chữ mới có chủ đích: nhãn nút ở `advisor-cv-roadmap.test.tsx`, danh sách khóa ở `ad23-haido-keys.test.ts`.
- Lần đầu `eslint` báo `react-hooks/set-state-in-effect` khi đọc câu trả lời trong effect: chuyển sang store `useSyncExternalStore`.
- Lần đầu cổng AD-23 đỏ vì test gọi `localStorage.getItem`: đổi sang đọc thuộc tính của `Storage`.
- `cd web && npx vitest run`: **472 passed (39 file)**. `npx tsc --noEmit` và `npx eslint .`: sạch. Cổng: 10/10.

## Đợt #355 (2026-12-02)

Lý do: sửa `web/app/components/advisor/cv-advisor-form.tsx`: câu đồng ý nêu Anthropic (Mỹ) và các loại thông tin bị xóa. Phần trả lời kỹ năng thiếu và danh sách bổ sung CV không đổi; test #119 vẫn tìm ô đồng ý bằng "Tôi đồng ý gửi nội dung CV".

RED và GREEN: `specs/355-xoa-dinh-danh-cv/tdd.md`.

## Đợt sửa nút sao chép (2026-12-02)

Lý do: người dùng báo "Sao chép link lộ trình" không hoạt động. Code gọi `navigator.clipboard?.writeText` rồi luôn báo đã chép, kể cả khi trình duyệt không có Clipboard API (http, IP LAN, trình duyệt nhúng Zalo/Facebook) hoặc từ chối ghi; lỗi bị nuốt. Thêm `web/lib/clipboard.ts` (`copyText`): thử Clipboard API, hỏng thì chép qua textarea ẩn và `execCommand("copy")`, cả hai hỏng thì trả `false`; màn hình khi đó hiện ô chữ chỉ đọc để tự chép, không báo "đã chép". Áp dụng cho nút "Sao chép danh sách" của khung bổ sung CV (#201). AC của #201 không đổi.

- RED: `cd web && npx vitest run tests/copy-text.test.ts tests/advisor-compare-share.test.tsx`: **6 fail** (4 test `copyText` với stub luôn trả `true`; link chia sẻ vẫn báo "Đã sao chép link" khi không chép được; nút không trở về "Sao chép" sau khi đổi cấp). `npx vitest run tests/cv-gap-triage.test.tsx -t "không chép được"`: **1 fail** (vẫn báo "Đã sao chép").
- GREEN: `cd web && npx vitest run`: **554 passed (43 file)**; `tsc`, `eslint` sạch.

## Đợt 2026-12-07

Thêm cv_gaps, dùng một lần gọi có schema và ánh xạ operation 1. Giao diện dùng tiến trình SSE và còn đọc JSON cũ. Đọc bằng chứng ở specs/194-ket-qua-cv, specs/203-tien-trinh-cv, specs/204-kiem-thu-cv-rieng-tu.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor-roadmap`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.