# Implementation Plan: Test hồ sơ kỹ năng theo AC của #111

**Branch**: `gh-111-ho-so-ky-nang` | **Date**: 2026-11-16 | **Spec**: [spec.md](spec.md)

## Summary

Một file test web, bảy test theo bảy AC của #111, cộng một test khóa tên. Dùng helper thay `fetch` theo đường dẫn (`web/tests/helpers/skill-profile.ts`).

## Technical Context

**Language/Version**: TypeScript, Vitest, Testing Library

**Testing**: `cd web && npx vitest run tests/fr18-fr19-us-a2-ac.test.tsx`

## Project Structure

```text
web/tests/fr18-fr19-us-a2-ac.test.tsx   # mới
web/tests/helpers/skill-profile.ts      # mới, dùng chung với test của #150, #152, #153, #206, #207
```

**Structure Decision**: Test khóa tên đọc chính file test bằng `node:fs` (môi trường Vitest có Node), không cần cấu hình reporter.

## Complexity Tracking

Không có.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Test riêng của issue này (file do issue này thêm) đổi: `web/tests/helpers/skill-profile.ts` (thêm fixture và route `language-shares` cho helper dùng chung của màn hồ sơ kỹ năng). Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.
