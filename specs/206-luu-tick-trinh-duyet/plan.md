# Implementation Plan: Lưu kỹ năng đã tick trong trình duyệt

**Branch**: `gh-111-ho-so-ky-nang` | **Date**: 2026-11-16 | **Spec**: [spec.md](spec.md)

## Summary

`SkillProfileScreen` đọc hồ sơ bằng `useSyncExternalStore` qua `web/lib/profile-store.ts` (server và lần hydrate đầu thấy hồ sơ rỗng, nên HTML không lệch), và gọi `saveProfile()` (bọc `writeProfile()`) mỗi lần tick, bỏ tick, đổi vai trò hay cấp. Bộ nhớ bị chặn thì hồ sơ vẫn đổi trong phiên. Không sửa `haido-keys.ts`.

## Technical Context

**Language/Version**: TypeScript, React 19

**Testing**: `cd web && npx vitest run tests/fr14-luu-tick-trinh-duyet.test.tsx`; cổng `tools/gates/check_gates.py` (AD-23).

**Constraints**: AD-23 (danh sách khóa đóng), AD-22 (trần 200 mã).

## Project Structure

```text
web/lib/profile-store.ts                                # mới: hồ sơ cho useSyncExternalStore (bọc readProfile/writeProfile)
web/app/components/skill-profile/skill-profile-screen.tsx  # đọc/ghi hồ sơ
web/tests/fr14-luu-tick-trinh-duyet.test.tsx               # mới
```

**Structure Decision**: Một store nhỏ thay cho đọc trong `useEffect` (lint `react-hooks/set-state-in-effect` chặn `setState` đồng bộ trong effect). Store không gọi `localStorage`, nên cổng AD-23 vẫn giữ một module duy nhất.

## Complexity Tracking

Không có.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Test riêng của issue này (file do issue này thêm) đổi: `web/tests/helpers/skill-profile.ts` (thêm fixture và route `language-shares` cho helper dùng chung của màn hồ sơ kỹ năng). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.
