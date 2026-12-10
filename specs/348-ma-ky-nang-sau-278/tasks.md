# Tasks: Mã kỹ năng cho thẻ còn sót sau #278

**Input**: `specs/348-ma-ky-nang-sau-278/`

Test đứng trước code; mỗi test mới phải đỏ trước (tdd.md).

## Phase 1: Tests (RED)

- [x] T001 `tests/domain/test_gh348_vocab.py`: AC1 (khóa từ 20 tin, 262 dòng loại trừ), AC2 (dòng quyết định, tám mã mới), AC3 (`scan_skip`), AC4 (phiên bản, mã cũ)
- [x] T002 `tests/domain/test_gh340_leadership.py`: #340

## Phase 2: Implementation (GREEN)

- [x] T010 `haido_core/vocab/skills_seed.json`: 8 mã, 56 bí danh, `scan_skip` +10, `leadership` +6 bí danh, `version`
- [x] T011 `haido_core/vocab/skills_excluded.json`: +262 dòng
- [x] T012 `web/tests/fixtures/skills.json` và `posting-read-*.json`: sinh lại
- [x] T013 Test cũ đổi kỳ vọng vì từ vựng lớn lên (`test_gh278_vocab.py`; ghi trong tdd.md)
- [x] T014 `docs/data/vocabulary.md`: bảng tỷ lệ #348
- [x] T015 Chạy toàn bộ test, ruff, vitest
- [x] T016 Dòng ngày 2026-12-10 vào `tdd.md` của các issue có `specs/` chung file

## Phase 3: Sau merge

- [ ] T020 Sau deploy, chạy `skill_gaps.py` trên prod: bảng "sau" theo vai trò, 0 khóa thiếu
