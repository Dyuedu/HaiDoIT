# Implementation Plan: Mã kỹ năng cho thẻ còn sót sau #278

**Branch**: `gh-340-348-tu-vung` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/348-ma-ky-nang-sau-278/spec.md`

## Summary

Áp dụng quyết định đã duyệt `quyet-dinh-2026-12-10.json` vào `skills_seed.json` và `skills_excluded.json`, như #278 đã làm. Không đổi code nạp, không đổi lược đồ DB. Làm chung đợt với #340.

## Technical Context

**Language/Version**: Python 3.13. **Dependencies**: không thêm. **Storage**: file JSON `haido_core/vocab/`. **Testing**: `uv run pytest tests/domain/test_gh348_vocab.py -q` (Postgres `haido_test` cổng 5433 cho bộ đầy đủ). **Constraints**: không gọi mạng (AD-9); mã cũ không mất; một khóa đã bỏ dấu thuộc một mã. **Scale**: 273 mã, 420 dòng loại trừ.

## Constitution Check

- AD-2: không thêm phép. AD-9: không LLM. AD-10: từ vựng có phiên bản; đổi thì quét lại (#283). AD-25: không migration.

## Project Structure

```text
specs/348-ma-ky-nang-sau-278/   (spec, plan, tasks, research, data-model, tdd, de-xuat-tu-vung, gaps-2026-12-10.json, quyet-dinh-2026-12-10.json)
```

```text
haido_core/vocab/skills_seed.json       # 8 mã mới, 56 bí danh, scan_skip +10, version seed-2026-12-10
haido_core/vocab/skills_excluded.json   # +262 dòng, version excluded-2026-12-10, snapshot 2026-12-10
docs/data/vocabulary.md                 # bảng tỷ lệ #348
web/tests/fixtures/skills.json          # sinh lại từ GET /api/v1/skills
web/tests/fixtures/posting-read-*.json  # chỉ đổi vocab_version (sinh lại từ POST /api/v1/posting-reads)

tests/domain/test_gh348_vocab.py        # mới
tests/domain/test_gh278_vocab.py        # đếm mã (273), đếm dòng loại trừ (158 + 262), snapshot loại trừ
```

## Spec của issue cũ cập nhật cùng commit

Các issue có `specs/` mà `plan.md`/`tasks.md` nhắc `skills_seed.json`, `skills_excluded.json`, `classify.toml`, `fixtures/skills.json` hoặc `vocabulary.md` được thêm một dòng ngày 2026-12-10 vào `tdd.md` (không AC nào đổi). Issue cũ chưa có `specs/` mà từng đụng các file này: ghi ở mô tả PR.

## Rủi ro

- Thêm bí danh đổi số lượt quét của mọi tin; `ingest` kế tiếp quét lại khi `vocab_version` đổi.
- Số tin loại trừ lấy từ snapshot 2026-12-10, không cập nhật khi snapshot mới.
