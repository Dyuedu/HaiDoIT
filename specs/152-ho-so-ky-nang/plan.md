# Implementation Plan: Hồ sơ kỹ năng của một vai trò ở một cấp

**Branch**: `gh-111-ho-so-ky-nang` | **Date**: 2026-11-16 | **Spec**: [spec.md](spec.md)

## Summary

Thay trang giữ chỗ `/ho-so-ky-nang` bằng màn thật: server page đọc `searchParams`, client component `SkillProfileScreen` ghép ô chức danh (#150), ô Vai trò, ô Cấp bậc, danh sách kỹ năng có tick (#152, #153), ô tìm kỹ năng (#207), lưu hồ sơ (#206). Số đọc `skill-rates` với `have=`; tên kỹ năng đọc `GET /api/v1/skills`.

## Technical Context

**Language/Version**: TypeScript, Next.js 16, React 19, Tailwind 4, Vitest + Testing Library

**Primary Dependencies**: Không thêm gói.

**Testing**: `cd web && npx vitest run`; `npx tsc --noEmit`, `npm run lint`, `npm run build`; Chrome headless 360px.

**Constraints**: AD-17, AD-22, AD-23, DEC-6, FR-25, DoD 360px và bàn phím.

## Project Structure

```text
web/lib/profile-store.ts                                # mới: hồ sơ cho useSyncExternalStore (bọc readProfile/writeProfile)
web/lib/skill-rates.ts                                  # mới: kiểu, fetchSkillRates, kiểm envelope
web/lib/skill-profile-view.ts                           # mới: buildSkillProfileView, learningPathHref
web/lib/newcomer-roles-view.ts                          # sửa chú thích skillProfileHref (không còn giữ chỗ)
web/app/ho-so-ky-nang/page.tsx                          # thay trang giữ chỗ
web/app/components/skill-profile/skill-profile-screen.tsx  # mới
web/app/components/skill-profile/skill-list.tsx         # mới
web/tests/fr19-skill-profile.test.tsx                   # mới
web/tests/fr37-newcomer-list.test.tsx                   # bỏ test trang giữ chỗ (đã thay)
web/tests/helpers/skill-profile.ts                      # mới: thay fetch theo đường dẫn
web/tests/fixtures/skill-rates-*.json, skills.json      # mới, sinh từ API giả
```

**Structure Decision**: View model riêng như `newcomer-roles-view.ts`, để component chỉ render chuỗi. Dùng lại `FilterSelect`, `LoadError`, `SnapshotCaption`.

## Complexity Tracking

- `web/app/ho-so-ky-nang/page.tsx` và `web/tests/fr37-newcomer-list.test.tsx` thuộc #147/#148 (có `specs/`): thêm đợt TDD; FR-005 của #147 đã báo trước trang này sẽ bị thay.
- `web/lib/newcomer-roles-view.ts` thuộc #147: chỉ sửa chú thích.

## Thay đổi sau merge (2026-11-25, #217)

`web/lib/skill-profile-view.ts`: `learningPathHref` nhận `skill` tùy chọn. Hành vi của issue này không đổi.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Test riêng của issue này (file do issue này thêm) đổi: `web/tests/helpers/skill-profile.ts` (thêm fixture và route `language-shares` cho helper dùng chung của màn hồ sơ kỹ năng). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.
