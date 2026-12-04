# Tasks: Gọn gốc repo

**Input**: `specs/369-gon-goc-repo/`

## Phase 1: Test

- [x] T001 `tests/tools/test_gh369_goc_repo.py`: thư mục cấp một, không còn đường dẫn cũ, có DoD và DESIGN ở `docs/`

## Phase 2: Implementation

- [x] T002 Tag `archive/bmad` tại commit trước khi xóa
- [x] T003 Chuyển DOD, DESIGN, EXPERIENCE ra `docs/`; xóa `_bmad-output/`, `haido_pipeline/`
- [x] T004 Dời `prototype/`, `reports/`, `research/` vào `docs/`; `loadtest/` vào `tools/`
- [x] T005 Sửa các chỗ trỏ tới (xem `plan.md`); `test_gh342` theo đường dẫn mới; cập nhật specs #342 nếu có
- [x] T006 Xóa thư mục local `chrome_topcv_profile/`, `research_notes/`

## Phase 3: Kiểm

- [x] T007 `uv run pytest -q`, test scraper, `tools/gates/check_gates.py`
