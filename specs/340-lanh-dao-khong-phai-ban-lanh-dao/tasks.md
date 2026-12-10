# Tasks: "Lãnh đạo" đứng riêng không phải kỹ năng lãnh đạo

**Input**: `specs/340-lanh-dao-khong-phai-ban-lanh-dao/`

## Phase 1: Tests (RED)

- [x] T001 `tests/domain/test_gh340_leadership.py`: cụm công ty không ra `leadership`, cụm kỹ năng vẫn ra, `lanh dao` tra được nhưng không quét, bí danh cũ còn, phiên bản đổi

## Phase 2: Implementation (GREEN)

- [x] T010 `haido_core/vocab/skills_seed.json`: `scan_skip` thêm `lanh dao`; `leadership` thêm 6 bí danh; `version` = `seed-2026-12-10`
- [x] T011 Đo tỷ lệ tin có `leadership` trên mẫu 2026-11-05 trước và sau bằng `skill_counts` (tdd.md)
- [x] T012 `docs/data/vocabulary.md`: ghi chú #340

## Phase 3: Sau merge

- [ ] T020 Sau deploy, `ingest` quét lại tin trong cửa sổ vì `vocab_version` đổi; kiểm số tin `leadership` trên prod
