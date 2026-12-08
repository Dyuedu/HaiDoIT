# Red–Green

## RED 2026-12-06

Vitest: 1 failed, 25 passed. Tick có hiệu lực nhưng không có thông báo mất lưu.

## GREEN cục bộ 2026-12-07

Test chặn localStorage vẫn tick và nhận cảnh báo đã qua. Trạng thái bộ nhớ giữ qua remount trong cùng tài liệu.


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi, nên không có RED riêng; GREEN: `cd web && npx vitest run` xanh (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).
