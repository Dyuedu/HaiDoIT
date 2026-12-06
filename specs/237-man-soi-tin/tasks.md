# Tasks: Màn "Soi tin" (#233, #236, #237)

Task test đứng trước task code.

- [x] T1 Viết `web/tests/gh237-soi-tin-view.test.ts` (đếm ký tự, từ chối, kết quả có và không hồ sơ, `not_enough_data`, `no_skills`, chân trang, lỗi). Chạy, ghi RED.
- [x] T2 Viết `web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx` (#233, #236, #237, lỗi). Chạy, ghi RED.
- [x] T3 Viết `web/lib/posting-view.ts`.
- [x] T4 Viết `paste-form.tsx`, `role-level-bar.tsx`, `match-result.tsx`, `soi-tin-screen.tsx` trong `web/app/components/soi-tin/`.
- [x] T5 Sửa `web/app/soi-tin/page.tsx`.
- [x] T6 Chạy lại hai file test, ghi GREEN; chạy vitest toàn bộ, `tsc --noEmit`, `npm run lint`, `npm run build`, cổng kiểm.
- [x] T7 Áp quy tắc "sửa code thuộc issue đã có spec": ghi đợt #237 vào `tdd.md` của spec chạm tới `web/app/soi-tin/page.tsx`.
