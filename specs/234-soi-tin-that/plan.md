# Implementation Plan: Soi tin dán có số thật

**Branch**: `gh-234-soi-tin-that` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

**Input**: `specs/234-soi-tin-that/spec.md`

## Summary

`StatMarket.posting_check` thay `raise CheckUnavailable` bằng: `skill_rates(role, level)` (quay về mọi cấp khi `UnknownCell`, kèm `fallback_label`), `build_match(rates.data, skills, have, rules.posting_match_weights, rules.config_version)`, `market` và `warnings` `not_ready`, `meta` của `skill_rates`. Cổng FR-22 thêm phép kiểm mức khớp.

## Technical Context

Python, FastAPI, SQLAlchemy, Postgres thật cho test `stat`. Không đổi schema, migration, fixture, web.

## Files

```text
haido_api/stat_market.py                   (posting_check thật, _posting_rates, docstring)
haido_api/routes/market.py                 (docstring và mô tả 503: stat không ném nữa)
haido_api/market_source.py                 (docstring CheckUnavailable)
haido_api/posting_match.py                 (docstring: stat theo cùng quy ước nhóm)
deploy/compose.demo.yml, compose.loadtest.yml, compose.prod.yml (chú thích)
docs/api/openapi.json                      (sinh lại: mô tả 503)
tools/gates/check_gates.py                 (cổng FR-22: _fr22_match_probe, _fr22_match_hits)
tools/gates/deferred.json                  (FR-22: chỉ còn tín hiệu và câu Insights)
tests/api/test_gh234_soi_tin_stat.py       (mới)
tests/api/test_ad17_meta_nguon_stat.py     (posting-check trả 200 ở nguồn stat)
tests/deploy/test_gh230_posting_nguon_prod.py (stat là bản thật)
tests/tools/test_fr22_tat_dinh.py          (cổng mức khớp)
specs/234-soi-tin-that/*, specs/230-hinh-soi-tin/*, specs/139-cong-tat-dinh-lo-trinh/*, tdd.md của các issue chung file
```

## Rủi ro

Nhãn quay về: khi `skill_rates` tự quay về qua `CellSelector` thì nhãn là của nó (bằng `skill-rates`); nhãn của `_posting_rates` chỉ dùng khi `skill_rates` ném `UnknownCell` ở cấp đã chọn.

- `.github/workflows/ci.yml`: job `gates` cài phụ thuộc bằng uv và chạy cổng bằng `uv run` (đợt CI, 2026-12-06).

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
