# Nhật ký TDD: Chế độ Sáng / Tối toàn hệ thống

**Spec**: [spec.md](spec.md)

## Đợt 1 — 2026-11-27

- **RED**: `cd web && npx vitest run tests/theme-mode.test.tsx tests/ad23-haido-keys.test.ts` → `2 failed (files) | 6 failed, 8 passed (14 tests)` (chưa có `haido:theme`, chưa có nút chuyển giao diện trong `AppHeader`, chưa có `:root[data-theme="light"]`, `FilterSelect` còn ép `[color-scheme:dark]` và `soi-tin` dùng hex nền tối).
- **Cổng AD-23**: Lượt chạy trung gian báo `AD-23 FAIL` do `web/tests/theme-mode.test.tsx` gọi trực tiếp `window.localStorage.getItem/setItem`; sửa test đi qua `readTheme`/`writeTheme` từ `@/lib/haido-keys`.
- **GREEN**:
  - `.venv\Scripts\python.exe tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24 AD-23` → `10 pass, 0 skipped, 0 failed`.
  - `npx vitest run` → `36 passed (36) | 450 passed (450)`.
  - `npx tsc --noEmit` → thoát `0`.
  - `npm run lint` (`eslint .`) → `0 errors, 0 warnings`.
  - `npm run build` (`next build`) → thoát `0`, các trang tĩnh `○ /`, `○ /insights`, `○ /soi-tin` vẫn giữ static generation (lượt đầu sau khi dọn `.next` báo `SecurityFatalError` của Next 16.4.4, chạy lại thoát `0`).

## Đợt khôi phục mục Soi tin (2026-12-02)

Lý do: commit `938ad1e` bỏ mục "Soi tin" khỏi `NAV_ITEMS` trong `web/app/components/app-header.tsx`, làm bước "Verify web runtime and proxy" của CI (nav 4 link, `/soi-tin` có `aria-current`) đỏ trên PR #354. Thêm lại mục; nút đổi giao diện và bố cục header không đổi.

- RED: `cd web && npx vitest run tests/app-header-nav.test.tsx`: **2 fail**. `expected [ '/', '/insights', '/co-van' ] to deeply equal [ '/', '/insights', '/co-van', …(1) ]`; `expected [] to deeply equal [ '/soi-tin' ]`.
- GREEN: lệnh trên **2 passed**; `npx vitest run`: **547 passed (42 file)**; `tsc`, `eslint` sạch.

## Đợt 2026-12-04 (#182): nút mở chi tiết thành phố

Lý do: #182 sửa web/app/components/map/map-3d.tsx để thêm nút "Xem chi tiết" và panel chi tiết thành phố. Hành vi của màu theo chủ đề sáng tối của lối 3D không đổi; không AC nào của issue này đổi.

- GREEN: `cd web && npx vitest run` → 46 file, 594 passed (không RED mới: không có hành vi cũ nào đổi).

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `web/app/globals.css` chỉ đổi chú thích: token lấy từ `docs/design/DESIGN.md`. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #237 (2026-12-06)

Lý do: #237 sửa `web/app/soi-tin/page.tsx` (bỏ nhãn "Đang phát triển", hiện màn Soi tin; vẫn dùng token của hai theme). Hành vi và AC của issue này không đổi. RED/GREEN: `specs/237-man-soi-tin/tdd.md`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`check_gates`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `web/app/components/insights/overview/charts.tsx` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.
