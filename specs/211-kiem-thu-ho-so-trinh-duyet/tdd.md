# Red–Green

## RED 2026-12-06

Vitest: 1 failed, 25 passed. Ca bộ nhớ bị chặn thiếu thông báo.

## GREEN cục bộ 2026-12-07

Test bổ sung FR-14/AD-23 đã qua, cùng suite Hồ sơ, Cố vấn, Soi tin.


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326)

Lý do sửa: #211 mở lại vì AC2 (tên test phải có mã FR/AD) chưa đủ. Đổi tên 5 test, không đổi thân test:

- `web/tests/advisor-compare-share.test.tsx`, `web/tests/cv-gap-triage.test.tsx`: test xóa dữ liệu thêm "FR-14 AD-23".
- `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx`: hai test có / không hồ sơ thêm "FR-14".
- `web/tests/fr19-skill-profile.test.tsx`: test bộ nhớ bị chặn thêm "FR-14 AD-23".

Chỉ đổi tên nên không có RED. GREEN: `npx vitest run` bốn file trên → 74 passed.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `web/tests/cv-gap-triage.test.tsx`: thêm test câu đồng ý, bảng `cv_gaps` và sao chép thành công (#204); hàm dựng envelope nhận thêm cờ `withGaps`, test cũ không đổi.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.