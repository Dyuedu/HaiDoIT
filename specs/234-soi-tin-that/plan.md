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
