# Implementation Plan: API đọc tỷ lệ kỹ năng thật

**Branch**: `gh-151-ty-le-ky-nang-that` | **Date**: 2026-11-17 | **Spec**: [spec.md](spec.md)

## Summary

Thêm test khóa hai ràng buộc của lớp đọc (`meta` mọi nơi có số; không tổng hợp `job_*`) cho nguồn `stat`. Mã đọc là `StatMarket.skill_rates` của #151.

## Technical Context

**Language/Version**: Python 3.13, FastAPI

**Testing**: `uv run pytest tests/api/test_ad17_meta_nguon_stat.py tests/api/test_fr19_skill_rates_stat.py -q` (cần `HAIDO_TEST_DATABASE_URL`); `python tools/gates/check_gates.py --require AD-7 AD-17`.

**Constraints**: AD-7 (không tổng hợp trên `job_*`), AD-17 (Envelope).

## Project Structure

```text
tests/api/test_ad17_meta_nguon_stat.py     # mới: mọi route có số, nguồn stat
tests/api/test_fr19_skill_rates_stat.py    # mới (của #151): test AD-7 ghi lại SQL
```

**Structure Decision**: Không file mã nào chỉ của issue này; xem `specs/151-ty-le-ky-nang-that/plan.md`.

## Complexity Tracking

- Không đụng file nào của issue cũ.

**Cập nhật 2026-11-27 (#230)**: các file sau của issue này được #230 sửa thêm, hành vi không đổi: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr19_skill_rates_stat.py`. Xem `specs/230-hinh-soi-tin/plan.md`.

## Sửa sau (2026-12-04, #369)

`tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Xem `specs/369-gon-goc-repo/`.
