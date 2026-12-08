# Implementation Plan: Tìm kỹ năng bằng tiếng Anh và tiếng Việt

**Branch**: `gh-111-ho-so-ky-nang` | **Date**: 2026-11-16 | **Spec**: [spec.md](spec.md)

## Summary

`web/lib/vocab.ts`: đọc `GET /api/v1/skills`, `foldText` (cùng luật `fold` của Python), `searchSkills`. Component `skill-search.tsx` trên màn hồ sơ kỹ năng: ô tìm, tối đa 8 kết quả là checkbox, câu "không có kết quả" qua `role="status"`.

## Technical Context

**Language/Version**: TypeScript, React 19

**Testing**: `cd web && npx vitest run tests/fr13-tim-ky-nang-song-ngu.test.tsx`

**Constraints**: AD-22 (chỉ lọc, không đếm), FR-13.

## Project Structure

```text
web/lib/vocab.ts                                      # mới: fetchSkills, foldText, searchSkills
web/app/components/skill-profile/skill-search.tsx     # mới
web/tests/fr13-tim-ky-nang-song-ngu.test.tsx          # mới
web/tests/fixtures/skills.json                        # mới, response của GET /api/v1/skills
```

**Structure Decision**: Không thêm Fuse.js; luật bỏ dấu viết lại vài dòng theo `fold` của repo, để web và API cùng một luật.

## Complexity Tracking

Không có.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.
