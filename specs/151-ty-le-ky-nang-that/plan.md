# Implementation Plan: Tỷ lệ kỹ năng thật theo vai trò và cấp

**Branch**: `gh-151-ty-le-ky-nang-that` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

## Summary

`StatMarket.skill_rates` đọc `stat_skill_rates` và `stat_cells`, chọn ô bằng phép 2 theo `n_scanned`, nhóm bằng phép 4, dựng Envelope. Production chuyển nguồn sang `stat`.

## Technical Context

**Language/Version**: Python 3.13, FastAPI, SQLAlchemy 2, Pydantic 2

**Testing**: `uv run pytest tests/api/test_fr19_skill_rates_stat.py tests/deploy/test_gh151_ty_le_ky_nang_doc_snapshot_that.py -q` (cần `HAIDO_TEST_DATABASE_URL` trỏ DB `*_test`); toàn bộ `uv run pytest -q`.

**Constraints**: AD-2 (phép 2 và 4), AD-6, AD-7, AD-17 (cỡ mẫu theo `skill_count`), AD-5.

## Project Structure

```text
haido_api/stat_market.py                                   # skill_rates thật; _display_names, _mid_and_above, _skill_cell_stats, _skill_rate_rows
haido_core/domain/cells.py                                 # phép 2 (#106)
deploy/compose.prod.yml                                    # HAIDO_MARKET_SOURCE_SKILL_RATES: stat
docs/api/envelope-meta.md                                  # mô tả bản thật của skill-rates
tests/api/test_fr19_skill_rates_stat.py                    # mới
tests/api/test_ad17_meta_nguon_stat.py                     # mới (#103)
tests/deploy/test_gh151_ty_le_ky_nang_doc_snapshot_that.py # mới
web/lib/skill-rates.ts, web/lib/skill-profile-view.ts        # đợt 2: rows rỗng khi core_size = 0
web/app/components/skill-profile/skill-profile-screen.tsx   # đợt 2: câu giải thích thay danh sách
web/tests/fr19-skill-profile.test.tsx                       # đợt 2
```

**Structure Decision**: Phép 2 nhận bảng ô qua `lookup` dựng từ hai truy vấn theo khóa (ô của vai trò; `n_scanned` đã ghi); `stat_market.py` không có `select_cell` riêng. Đọc một lần mọi ô của vai trò (tối đa 9 hàng) thay vì một truy vấn mỗi ứng viên.

## Complexity Tracking

- `haido_api/stat_market.py`, `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_core/domain/registry.py`, `haido_core/domain/REGISTRY.md` thuộc nhiều issue cũ: thêm đợt TDD vào `tdd.md` của từng issue có `specs/` (danh sách ở `tdd.md` đợt 2026-11-17 của #151). Không AC cũ nào đổi: `skill-rates` thật là hành vi mới; `learning-path` và `skill-roles` ở `StatMarket` vẫn `UnknownCell`.
- `haido_api/routes/market.py` không sửa (docstring còn ghi "bản thật: #27", lỗi thời, để issue khác).

## Thay đổi sau merge (2026-11-25, #217)

`web/lib/skill-profile-view.ts`: `learningPathHref` nhận `skill` tùy chọn. Hành vi của issue này không đổi.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/routes/market.py`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr19_skill_rates_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm nội dung của #115). Test riêng của issue này (file do issue này thêm) đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (thêm liên kết "Xem kỹ năng hay đi cùng nhau" dưới phần ngoại ngữ; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `haido_api/fake_market.py`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
