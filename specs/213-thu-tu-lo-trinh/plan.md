# Implementation Plan: Thứ tự lộ trình qua phép 8

**Branch**: `gh-213-thu-tu-lo-trinh` | **Date**: 2026-12-01 | **Spec**: `specs/213-thu-tu-lo-trinh/spec.md`

## Summary

`order_topics` (mới) dựng `PathRequest` cho mọi nút, gọi `PathOrderer().order_path`, kiểm thứ tự chủ đề không đảo rồi tách theo chủ đề. `build_stages` dựng lại từng chủ đề theo thứ tự đó. `stat_path.ready`, bản giả (`fake_market`) và bản nháp đều đi qua `build_stages` nên không sửa. `advisor_service` và validator schema dùng `ordered_codes` (cùng phép 8, không cạnh trong chặng).

## Technical Context

**Language/Version**: Python 3.13. **Dependencies**: không thêm. **Testing**: pytest, cổng `tools/gates/check_gates.py` (FR-22). **Storage**: không đổi.

## Các file

- `haido_api/learning_path.py`: thêm `order_topics`; `build_stages` dùng nó; bỏ `order_key`.
- `haido_api/schemas/learning_path.py`: bỏ `order_key` và `_GROUP_RANK`; thêm `band_of`, `path_skill_input`, `ordered_codes`; validator thứ tự gọi `ordered_codes`.
- `haido_api/advisor_service.py`: `ordered_codes` thay `order_key`.
- Test: `tests/api/test_gh213_order_path.py` (mới).
- Không đổi: `haido_core/domain/path_order.py`, `tools/gates/check_gates.py`, `web/`, fixture web.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

## Đợt #371 (2026-12-05)

`tests/api/test_gh213_order_path.py` dùng `load_paths()` thay `REVIEWED` (không còn dấu rà soát). `haido_api/stat_market.py`, `haido_api/stat_path.py` đổi theo `specs/371-noi-dung-lo-trinh/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
