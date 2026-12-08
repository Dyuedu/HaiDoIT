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

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`learning-path.ts`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx` — chỉ đổi tên test (thêm mã FR-14 / AD-23 cho #211), thân test không đổi. Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.