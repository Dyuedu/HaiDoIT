# Implementation Plan: Test danh sách người mới

**Branch**: `gh-148-test-nguoi-moi` | **Date**: 2026-11-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification từ `specs/148-test-nguoi-moi/spec.md`

## Summary

Thêm test cho các chỗ hở G1–G5 của review PR #291. Chỉ một đoạn code sản phẩm đổi: bảo vệ entry > n trong `StatMarket.newcomer_roles` (G5). Còn lại là test.

## Technical Context

**Language/Version**: Python 3.12 (FastAPI, SQLAlchemy), TypeScript (Next.js, Vitest, Testing Library)

**Storage**: Postgres test (127.0.0.1:5433; đợt 2 dùng DB riêng `fx148_test`); không đổi schema

**Testing**: pytest (`HAIDO_TEST_DATABASE_URL=...`), `cd web && npx vitest run`

**Project Type**: web (API + web)

## File sẽ sửa

```text
haido_api/stat_market.py                       # G5: RuntimeError khi entry > n
tests/api/test_fr37_newcomer_roles_stat.py     # G1, G2 (API), G5; đợt 2: F2 (n riêng), F4 (biên 30/29), F5 (rowcount)
web/tests/fr37-newcomer-list.test.tsx          # G1, G2, G3, G4 (web); đợt 2: F1 (mọi dòng), F3 (DEC-6 rộng)
specs/148-test-nguoi-moi/*                     # spec, plan, tasks, research, data-model, tdd
specs/144-hinh-nguoi-moi, 145-doc-so-tin-entry, 146-tra-so-nguoi-moi,
specs/147-man-nguoi-moi, 163-loc-ban-do-theo-cap-bac, 280-loc-so-nam-kinh-nghiem
                                               # ghi chú ngày 2026-11-13 và đợt TDD mới
```

## Specs của issue khác bị chạm

- `haido_api/stat_market.py`: #144, #145, #146, #163, #280 (có `specs/`). Đợt 2 không đổi file này.
- `tests/api/test_fr37_newcomer_roles_stat.py`: #145, #146.
- `web/tests/fr37-newcomer-list.test.tsx`: #147.
- Đợt 2 chỉ sửa hai file test trên và `specs/148-test-nguoi-moi/`; không chạm file code sản phẩm mới nên không cần đợt mới ở spec của issue khác.

## Issue cũ cần ghi trong mô tả PR

`git log --format='%h %s' -- haido_api/stat_market.py` có các issue chưa có thư mục `specs/`, nên phải ghi tên trong mô tả PR (đợt 1 đã ghi sai là không có):

- #93 (`190f2e9`, tỷ trọng thành phố, bước publish, nguồn stat)
- #162, #259, #263 (`5a4d9e9`, bản đồ đọc snapshot thật, nguồn theo tin được đếm, loại LinkedIn)

Hai file test không có issue cũ nào thiếu `specs/`.

## Rủi ro

- Test DEC-6 quá rộng sẽ bắt số trong khung "Nguồn và lưu ý"; đã loại khung đó (điểm mở 1 ở spec).
- Bảo vệ entry > n chỉ chạy trong `StatMarket`; `FakeMarket` không đọc DB nên không cần.

## Ghi chú 2026-11-15 (gộp main vào #212)

`tests/api/test_fr37_newcomer_roles_stat.py`: lời dựng `create_app` thêm `"learning_path": fake`. `haido_api/stat_market.py` thêm `learning_path` (ném `UnknownCell`, chờ #216), `newcomer_roles` giữ nguyên.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `haido_api/stat_market.py`, `tests/api/test_fr37_newcomer_roles_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
