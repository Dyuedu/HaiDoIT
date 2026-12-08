# Implementation Plan: Mở lộ trình học từ một kỹ năng còn thiếu

**Branch**: `gh-111-ho-so-ky-nang` | **Date**: 2026-11-16 | **Spec**: [spec.md](spec.md)

## Summary

Dòng kỹ năng chưa tick có liên kết `learningPathHref(role, level, skill)` tới `/co-van`. Trang `/co-van` thành trang giữ chỗ đọc `searchParams`: gọi tên vai trò, cấp, kỹ năng (tên lấy từ `GET /api/v1/skills` phía trình duyệt), nói lộ trình có ở sprint sau.

## Technical Context

**Language/Version**: TypeScript, Next.js 16, React 19

**Testing**: `cd web && npx vitest run tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx`

**Constraints**: DEC-6 (câu không số), FR-25 (không khuyên bỏ qua kỹ năng).

## Project Structure

```text
web/lib/skill-profile-view.ts                        # learningPathHref
web/app/components/skill-profile/skill-list.tsx      # liên kết của dòng chưa tick
web/app/co-van/page.tsx                              # trang giữ chỗ đọc role, level, skill
web/app/components/advisor/path-placeholder.tsx      # mới: gọi tên kỹ năng (client, đọc /api/v1/skills)
web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx       # mới
```

**Structure Decision**: Tên kỹ năng lấy qua API từ trình duyệt như màn hồ sơ, không import file JSON của Python vào web.

## Complexity Tracking

- `web/app/co-van/page.tsx` thuộc #1 (không có `specs/`): ghi trong mô tả PR.

## Thay đổi sau merge (2026-11-25, #217)

`web/app/co-van/page.tsx` thành màn lộ trình; `web/app/components/advisor/path-placeholder.tsx` bị xóa; `learningPathHref` nhận `skill` tùy chọn. Chi tiết: `specs/217-man-lo-trinh/plan.md`.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-list.tsx` (thêm liên kết "Hay đi cùng" (tên truy cập `Hay đi cùng <kỹ năng>`, cao tối thiểu 44px) ở mỗi dòng; ô tick và liên kết "Xem lộ trình học" không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại); `web/tests/fr18-fr19-us-a2-ac.test.tsx` (dòng 118 của AC7 FR-22: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }` (liên kết "Hay đi cùng Spring Boot" cũng chứa tên kỹ năng); vẫn kiểm `href` là `/co-van?role=backend&level=entry&skill=spring_boot`). Danh sách file và task của kế hoạch này không đổi. AC của #153 vẫn đúng: kịch bản 1 (kỹ năng chưa tick: tên là liên kết tới `/co-van?...&skill=spring_boot`), 2 (đã tick: không có liên kết tới lộ trình, ghi "Đã có") và 3 (tick thì liên kết lộ trình biến mất, bỏ tick thì trở lại) đều còn được kiểm bằng liên kết lộ trình; liên kết "Hay đi cùng" là liên kết khác (tới `/ky-nang-di-cung`), không phải liên kết tới lộ trình, nên không làm sai kịch bản nào.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.
