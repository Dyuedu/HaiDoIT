# Implementation Plan: Một cổng extract (#350)

**Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

## Summary

Model, prompt, effort, trần token chuyển vào `config/extract.toml` có phiên bản; gate bỏ tham số sampling, thêm `output_config.effort`, báo lỗi khi model từ chối; kết quả mang `extract`. Trần lượt theo IP tách ra `haido_api/rate_limit.py`, chỉ tin `X-Forwarded-For` từ proxy tin cậy; proxy web chuyển tiếp header.

## Technical Context

Python 3.13, FastAPI, httpx (giữ như mã cũ; chuyển sang SDK `anthropic` để sau, cần thêm dependency). Không đổi DB.

## Files

```text
config/extract.toml                      # Mới
haido_core/extract/gate.py               # Đọc config, bỏ temperature, effort, refusal, config_version
haido_core/extract/advisor.py            # Mang config_version, effort, max_tokens qua cổng
haido_core/extract/__init__.py           # Xuất tên mới
haido_api/rate_limit.py                  # Mới: client_ip, SlidingWindowLimiter, check_advisor_rate_limit
haido_api/routes/market.py               # Gọi check_advisor_rate_limit (chuyển code #350 sang rate_limit.py)
haido_api/schemas/learning_path.py       # ExtractTrace, AdvisorRoadmapData.extract
haido_api/advisor_service.py             # Điền extract
web/app/api/[...path]/route.ts           # POST chuyển tiếp x-forwarded-for
web/lib/advisor-roadmap.ts               # Kiểu extract
deploy/compose.prod.yml                  # HAIDO_TRUSTED_PROXIES
docs/api/openapi.json                    # Sinh lại
docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md   # Mới: đề xuất cho AC4
tests/core/test_extract_gate.py          # Viết lại
tests/api/test_gh350_cong_extract.py     # Mới
```

Spec cũ có file bị đụng: `cv-advisor-roadmap` (`advisor.py`, `schemas/learning_path.py`, `route.ts`, `advisor-roadmap.ts`), #343/#216/#309 (`compose.prod.yml`: chỉ thêm biến). `routes/market.py`: chỉ chuyển đoạn code do chính #350 thêm, không đổi route nào khác.

## Sửa sau (2026-12-04, #369)

`docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md` trỏ `epics.md` sang tag `archive/bmad`. Xem `specs/369-gon-goc-repo/`.

- Đợt #232 (2026-12-06): `haido_core/extract/gate.py`, `config/extract.toml`, `haido_api/rate_limit.py` thêm `output_schema`, bảng `[posting_read]` và bộ đếm tin dán; xem `specs/232-doc-tin-mo-hinh/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/routes/market.py` (thêm route `/language-shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/routes/market.py` (thêm route `/skill-pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/routes/market.py` (thêm route `/level-ladder`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
