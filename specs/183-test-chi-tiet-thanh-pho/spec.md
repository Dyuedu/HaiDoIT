# Feature Specification: Test màn chi tiết thành phố theo AC của #116

**Feature Branch**: `gh-182-man-chi-tiet-thanh-pho` (cùng nhánh với #182)

**Created**: 2026-12-04

**Status**: Implemented, chờ review và merge.

**Input**: GitHub issue [#183](https://github.com/Dyuedu/HaiDoIT/issues/183) — Test the city detail. Phục vụ story #116. Thiết kế và cách làm ở `specs/182-man-chi-tiet-thanh-pho/` (cùng đợt).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mỗi AC của #116 có một test mang mã FR (Priority: P1)

**Why this priority**: AC của #183.

**Independent Test**: `web/tests/fr34-city-detail-screen.test.tsx`, `web/tests/fr34-city-detail-view.test.ts`. Chạy MapScreen thật với `fetch` thay bằng fixture của API giả (`city-shares-*.json` và `city-detail-*.json`, cùng snapshot 2026-11-03).

**Acceptance Scenarios**:

1. **Given** hai file test, **When** đọc tên test, **Then** mỗi tên có mã `AC<số> FR-<số>`. (AC 2)
2. **Given** bốn AC của #116, **When** đối chiếu bảng, **Then** mỗi AC có test. (AC 1)

| AC của #116 | Test | Mã |
|---|---|---|
| 1. Chọn thành phố trên bản đồ hiện cơ cấu vai trò, tỷ lệ entry-level, tỷ lệ remote hoặc hybrid, cùng snapshot với bản đồ | `AC1 FR-34: chọn Hà Nội ở lối 2D mở chi tiết …`, `AC1 FR-34: chi tiết gửi đúng bộ lọc …` (cùng ba test mở từ 3D, Bảng, panel và view-model) | FR-34 |
| 2. Tin không nêu kiểu làm việc tính là "không ghi", không phải onsite | `AC2 FR-34: đủ mẫu …`, `AC2 FR-34: dưới ngưỡng …`, `AC2 FR-34: snapshot chưa đo …` | FR-34 |
| 3. Vai trò dưới 30 tin mờ như bản đồ | `AC3 FR-33: vai trò dưới 30 tin mờ như trên bản đồ …` | FR-33 |
| 4. Bấm vai trò mở hồ sơ kỹ năng (#111) | `AC4 FR-18: bấm một vai trò mở hồ sơ kỹ năng …` | FR-18 |

## Requirements *(mandatory)*

- **FR-001**: Mỗi test nói đúng một hành vi; test mở chi tiết, bộ lọc, focus, Esc, 404, thử lại là ngoài bảng AC nhưng cùng mang mã.
- **FR-002**: Hai bản fetch giả (`city-shares`, `city-detail`) dùng fixture cùng snapshot; mất khớp là lỗi của test, không vá trong màn.

## Success Criteria *(mandatory)*

- **SC-001**: Bốn AC của #116 có test, tên có mã FR.
