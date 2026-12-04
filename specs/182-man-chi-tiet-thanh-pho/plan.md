# Implementation Plan: Màn chi tiết thành phố

**Branch**: `gh-182-man-chi-tiet-thanh-pho` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Thêm `selectedCity` vào `MapScreen`, một nút mở ở mỗi lối xem, và panel `CityDetailPanel` gọi `fetchCityDetail` (#180) rồi dựng từ view-model thuần `buildCityDetailView`. Không đổi API, không đổi bảng.

## Technical Context

**Language/Version**: TypeScript, React 19, Next.js 16 (client component).

**Testing**: trong `web/`: `npx vitest run`, `npx tsc --noEmit`, `npx eslint .`, `npm run build`; ở gốc: `uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`.

**Constraints**: AD-22 (web không tính), AD-17, NFR-8 (mẫu nhỏ), FR-33, FR-34, DoD (360px, 44px, focus, `aria-label`).

## Project Structure

```text
web/lib/city-detail-view.ts                       # mới: buildCityDetailView, WORK_MODEL_CAVEAT, NOT_MEASURED_TEXT
web/lib/city-shares-view.ts                       # sửa: xuất lowSampleNoteText (nhãn mẫu nhỏ dùng chung với bản đồ)
web/app/components/map/city-detail-panel.tsx      # mới: panel, tải, lỗi, focus, Esc
web/app/components/map/detail-button.tsx          # mới: DetailButton, kiểu OpenDetail
web/app/components/map/map-screen.tsx             # sửa: selectedCity, mở và đóng, panel thay MapSummary
web/app/components/map/map-3d.tsx                 # sửa: nút "Xem chi tiết <nơi>" cho cột đang chọn
web/app/components/map/share-bars.tsx             # sửa: nút "Chi tiết" cạnh mỗi dòng
web/app/components/map/share-table.tsx            # sửa: nút trong ô tên dòng
web/tests/fr34-city-detail-view.test.ts           # mới
web/tests/fr34-city-detail-screen.test.tsx        # mới
web/tests/helpers/city-detail.ts                  # mới: fetch giả cho city-shares và city-detail cùng snapshot
web/tests/fr33-map-screen.test.tsx                # sửa: test Tab bỏ qua nút "Xem chi tiết"
```

## Quyết định

- 3D: nút riêng thay vì đổi hành vi bấm cột, để cơ chế "bấm để hiện tỷ trọng" và test của nó giữ nguyên.
- Bảng: nút nằm trong `<th scope="row">`, không thêm cột, nên các test đọc `cell` và `columnheader` giữ nguyên.
- Panel tự gọi `city-detail`, hủy bằng `AbortController` khi bộ lọc hoặc nơi đổi (cùng cách với `map-screen`); `focusOnOpen` là state, không phải ref (quy tắc `react-hooks/immutability`).
- Mờ bằng `data-low-sample` và opacity 0,4 của thanh, như cột 3D mờ; chữ vẫn đủ tương phản.
- Kiểu làm việc: danh sách chữ là bản tương đương dạng bảng, thanh `aria-hidden`.
