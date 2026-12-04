# Tasks: Màn chi tiết thành phố

**Input**: `specs/182-man-chi-tiet-thanh-pho/`

**Tests**: Viết trước theo `tdd.md`.

## Phase 1: Test

- [x] T001 `web/tests/fr34-city-detail-view.test.ts`: thứ tự, định dạng, entry, kiểu làm việc ba trạng thái, mờ theo `display`, đường dẫn hồ sơ, chú thích
- [x] T002 `web/tests/helpers/city-detail.ts`, `web/tests/fr34-city-detail-screen.test.tsx`: mở từ ba lối, bộ lọc gửi đi, tải lại, response muộn, focus, Esc, đóng, kiểu làm việc, mờ, hồ sơ, 404, thử lại, không đọc được
- [x] T003 Chạy RED, ghi `tdd.md`

## Phase 2: Implementation

- [x] T004 `web/lib/city-detail-view.ts`; xuất `lowSampleNoteText` ở `web/lib/city-shares-view.ts`
- [x] T005 `detail-button.tsx`, `city-detail-panel.tsx`
- [x] T006 `map-screen.tsx`, `map-3d.tsx`, `share-bars.tsx`, `share-table.tsx`
- [x] T007 Sửa test "Tab đi qua ..." của `fr33-map-screen.test.tsx`
- [x] T008 Chạy GREEN, ba mutant, vitest, tsc, eslint, build, cổng
- [x] T009 Một dòng có ngày vào `tdd.md` của các spec cũ cùng file (xem `tdd.md`)
