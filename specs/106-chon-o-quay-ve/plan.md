# Implementation Plan: Phép 2, chọn ô và thứ tự quay về

**Branch**: `gh-151-ty-le-ky-nang-that` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

## Summary

Cài thân hàm duy nhất của `select_cell` ở `haido_core/domain/cells.py`. Bảng ô do người gọi đưa qua `lookup`, nên module không biết DB hay API. `CellChoice` thêm `order` và cho phép `label = None`.

## Technical Context

**Language/Version**: Python 3.13

**Testing**: `uv run pytest tests/domain/test_ad2_select_cell.py tests/domain/test_ad2_registry.py -q`; `python tools/gates/check_gates.py --require AD-2`.

**Constraints**: AD-2 (một Protocol, một thân hàm, một đối tượng và một lô), AD-6 (không đổi phạm vi), AD-17 (cỡ mẫu theo phép đo).

## Project Structure

```text
haido_core/domain/cells.py                  # mới: CellSelector, CellStats
haido_core/domain/registry.py               # CellChoice: label | None, order
haido_core/domain/REGISTRY.md               # ghi phép 2 đã có thân hàm
tests/domain/test_ad2_select_cell.py        # mới
```

**Structure Decision**: Người gọi (`haido_api/stat_market.py`, #151) tạo `CellSelector` với `lookup` đọc `stat_cells` và `n_scanned`; phép không đọc config, DB hay đồng hồ.

## Complexity Tracking

- `registry.py` và `REGISTRY.md` thuộc #101, #139, #283, #285: thêm đợt TDD vào `tdd.md` của các issue có `specs/`. Hành vi và AC của các issue đó không đổi (thêm trường `order` có mặc định, `label` nới thành `str | None`; chưa có chỗ nào gọi `CellChoice`).

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr19_skill_rates_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Test riêng của issue này (file do issue này thêm) đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
