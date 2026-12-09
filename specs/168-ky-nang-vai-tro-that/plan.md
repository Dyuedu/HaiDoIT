# Implementation Plan: Tỷ lệ kỹ năng theo vai trò, số thật

**Branch**: `gh-168-ky-nang-vai-tro-that` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

## Summary

`StatMarket.skill_roles` chọn snapshot đọc được (như `skill_rates`), đọc một truy vấn `stat_skill_rates` của kỹ năng và các ô entry của `stat_cells`, dựng một dòng cho mỗi vai trò của config, xếp như bản giả, dựng `Envelope`. `skill_roles` kiểm mã kỹ năng với bộ từ vựng (`UnknownSkill`) trước khi mở kết nối, và ném `RuntimeError` khi dữ liệu mâu thuẫn (`n_scanned > n`, hoặc `n_with > 0` ở entry khi `all × all` có `n_with = 0`).

## Technical Context

**Language/Version**: Python 3.13, FastAPI, SQLAlchemy 2, Pydantic 2

**Testing**: `uv run pytest tests/api/test_fr09_skill_roles_stat.py tests/api/test_ad17_meta_nguon_stat.py -q` (cần `HAIDO_TEST_DATABASE_URL` trỏ DB `*_test`, host `127.0.0.1`); toàn bộ `uv run pytest -q`.

**Constraints**: AD-5, AD-7 (chỉ `stat_*`), AD-17 (cỡ mẫu `skill_count`).

## Project Structure

```text
haido_api/stat_market.py                                  # skill_roles thật; _skill_role_rows; docstring
deploy/compose.prod.yml                                   # chỉ sửa comment (đã đặt stat từ #166)
docs/api/envelope-meta.md                                 # skill-roles: bản thật; bảng nguồn
tests/api/test_fr09_skill_roles_stat.py                   # mới
tests/api/test_ad17_meta_nguon_stat.py                    # skill-roles vào REAL, seed ô role all
tests/api/test_fr09_skill_roles.py                        # bỏ test "stat luôn 404"; test đếm lần gọi factory; test UnknownSkill không mở kết nối
tests/deploy/test_gh166_ky_nang_vai_tro_doc_snapshot_that.py  # chỉ docstring
```

**Structure Decision**: Không thêm file deploy test mới: `test_gh309_*` đã sinh từ `SOURCE_ENV` kiểm prod `stat` và local `fake` cho mọi nguồn, `test_gh166_*` kiểm riêng biến này; test #168 sẽ lặp lại.

## Complexity Tracking

- `haido_api/stat_market.py`, `deploy/compose.prod.yml`, `docs/api/envelope-meta.md` và các test trên thuộc nhiều issue cũ: thêm đợt vào `tdd.md` của từng issue có `specs/` (liệt kê trong `tdd.md` của issue này). Không AC nào của #166 và #103 sai đi: xem `tdd.md`.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr09_skill_roles_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
