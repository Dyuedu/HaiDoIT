# Feature Specification: Gọn gốc repo

**Feature Branch**: `feat/362-363-minio-bronze` (gộp chung PR với #362, #363 theo lựa chọn của người dùng ngày 04/12/2026)

**Created**: 2026-12-04

**Status**: Implemented, chờ merge. Tag `archive/bmad` mới có ở local, cần push. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#369](https://github.com/Dyuedu/HaiDoIT/issues/369) — Trim the repo root to the folders the product uses.

## Quyết định của người dùng (04/12/2026)

- `_bmad-output/`: xóa khỏi cây, giữ bằng tag `archive/bmad`; chỗ nào nhắc tới thì trỏ sang tag.
- Xóa hai thư mục local không track: `chrome_topcv_profile/` ở gốc (crawler dùng `scraper/data/state/chrome_topcv_profile`) và `research_notes/`.
- Gộp chung PR với #362, #363.

Ba file trong `_bmad-output` vẫn đang được dùng nên chuyển ra trước khi xóa: `DOD.md` (PR template trỏ tới), `DESIGN.md` và `EXPERIENCE.md` (token giao diện mà `web/` ghi là nguồn).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gốc repo chỉ còn thư mục của sản phẩm (Priority: P1)

**Independent Test**: `tests/tools/test_gh369_goc_repo.py`.

**Acceptance Scenarios**:

1. **Given** các file được track, **When** lấy thư mục cấp một không bắt đầu bằng dấu chấm, **Then** đúng là `config`, `deploy`, `docs`, `haido_api`, `haido_core`, `scraper`, `specs`, `tests`, `tools`, `web`. (AC 1)
2. **Given** file được track ngoài `specs/` và `scraper/data/`, **When** tìm `_bmad-output`, **Then** mọi chỗ đều là link tới tag `archive/bmad`. (AC 2)
3. **Given** cùng các file đó, **When** tìm `haido_pipeline` hay đường dẫn `loadtest/` không có `tools/` đứng trước, **Then** không có. (AC 2, AC 3)
4. **Given** DoD và token giao diện, **When** mở `docs/DOD.md`, `docs/design/DESIGN.md`, `docs/design/EXPERIENCE.md`, **Then** có; PR template trỏ tới `docs/DOD.md`. (AC 2)
5. **Given** bộ lọc đường dẫn của deploy, `check_gates.py`, ruff, `.dockerignore`, `compose.loadtest.yml`, **When** chạy test và gate, **Then** xanh. (AC 3, AC 4)

### Edge Cases

- `specs/` là nhật ký, không sửa đường dẫn cũ trong đó (nhiều spec nhắc `_bmad-output/...`); tag `archive/bmad` giữ được các link đó.
- `scraper/data/` là dữ liệu, có chữ `prototype/` trong nội dung tin: không tính.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.
