# Implementation Plan: "Lãnh đạo" đứng riêng không phải kỹ năng lãnh đạo

**Branch**: `gh-340-348-tu-vung` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/340-lanh-dao-khong-phai-ban-lanh-dao/spec.md`

## Summary

Làm chung một đợt đổi dữ liệu với #348 (`specs/348-ma-ky-nang-sau-278/`): `lanh dao` vào `scan_skip`, thêm sáu bí danh cho `leadership`, `version` thành `seed-2026-12-10`. Không đổi code, không đổi lược đồ DB.

## Technical Context

**Language/Version**: Python 3.13. **Dependencies**: không thêm. **Storage**: file JSON `haido_core/vocab/`. **Testing**: `uv run pytest tests/domain/test_gh340_leadership.py -q`. **Constraints**: ánh xạ không gọi mạng hay mô hình (AD-9); mã cũ không mất.

## Constitution Check

- AD-9: không LLM; sửa dữ liệu có người duyệt. AD-10: từ vựng có phiên bản, đổi thì quét lại. AD-25: không migration.

## Project Structure

```text
haido_core/vocab/skills_seed.json        # scan_skip thêm lanh dao; leadership thêm 6 bí danh; version seed-2026-12-10
tests/domain/test_gh340_leadership.py    # mới
docs/data/vocabulary.md                  # ghi chú #340
specs/340-lanh-dao-khong-phai-ban-lanh-dao/
```

## Rủi ro

- "Lãnh đạo" đứng riêng ở câu có nghĩa kỹ năng không còn tính; đã duyệt (spec.md).
