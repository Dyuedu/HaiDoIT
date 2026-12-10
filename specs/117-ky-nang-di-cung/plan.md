# Implementation Plan: Kỹ năng hay đi cùng nhau (#117)

**Input**: `specs/117-ky-nang-di-cung/spec.md`

## Tóm tắt

`aggregate` đếm theo cụm cho ô entry toàn quốc của mỗi vai trò đủ mẫu, ghi `stat_skill_pairs` (thưa). API `GET /api/v1/skill-pairs?role=[&skill=]` đọc bảng này (hoặc dữ liệu giả) qua một hàm dựng chung, sắp theo số tin, cắt 10 cặp, đặt kỹ năng đã lọc đứng đầu. Web thêm trang `/ky-nang-di-cung` và hai liên kết vào màn Hồ sơ kỹ năng.

## File code

- Mới (Python): `haido_core/domain/skill_pairs.py`, `haido_core/db/migrations/versions/0017_haido_skill_pairs.py`, `haido_api/skill_pairs.py`.
- Sửa (Python): `haido_core/domain/display_policy.py` (`PAIR_SHARE`), `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ, mẫu `skill_count`), `haido_core/db/tables.py`, `haido_core/db/snapshot_store.py`, `haido_core/steps/aggregate.py`, `haido_api/schemas/market.py`, `haido_api/market_source.py`, `haido_api/fake_market.py`, `haido_api/stat_market.py` (`_has_skill_pairs`, `_entry_has_enough`, `_entry_scanned`), `haido_api/routes/market.py`, `haido_api/fixtures/fake_market.json`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`.
- Mới (web): `web/lib/skill-pairs.ts`, `web/lib/skill-pairs-view.ts`, `web/app/ky-nang-di-cung/page.tsx`, `web/app/components/skill-pairs/*`.
- Sửa (web): `web/app/components/skill-profile/skill-list.tsx`, `web/app/components/skill-profile/skill-profile-screen.tsx`, `web/lib/skill-profile-view.ts`; đường `/api/*` của web nếu có danh sách đường cho phép.

## File test

- Mới (Python): `tests/domain/test_gh117_skill_pairs_domain.py`, `tests/db/test_gh117_skill_pairs_table.py`, `tests/steps/test_gh117_skill_pairs_steps.py`, `tests/api/test_gh117_skill_pairs.py`, `tests/api/test_gh117_skill_pairs_stat.py`, `tests/tools/test_gh117_ad7.py`.
- Sửa (Python): các `tests/db/test_*` có assert head Alembic (thành `0017_haido_skill_pairs`), `tests/db/test_ad4_snapshot_schema.py` (thêm bảng), `tests/domain/test_ad17_display_policy.py`, `tests/api/test_ad17_routes.py`, `test_ad17_meta_nguon_stat.py`, `test_ad17_ordinal_allowlist.py`.
- Mới (web): `web/tests/gh117-skill-pairs-view.test.ts`, `web/tests/gh117-skill-pairs-screen.test.tsx` và `web/tests/fixtures/skill-pairs-{backend,backend.sql,game.not-enough,data_analyst.none}.json` (sinh từ API giả; chi tiết ở mục "Web" của `tdd.md`).
- Sửa (web, test cũ): `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (#153) và `web/tests/fr18-fr19-us-a2-ac.test.tsx` (#154): thu hẹp truy vấn liên kết về liên kết lộ trình (`name: /lộ trình/`), vì mỗi dòng thêm liên kết "Hay đi cùng".
- Sửa (Python, đợt 2026-12-08): `tests/api/test_ad17_web_fixtures.py` (ca `skill-pairs`), `tests/tools/test_gh117_ad7.py` (không MAX/MIN/SUM/AVG/COUNT ở đường đọc cặp).

## Rủi ro

- Số cặp là O(k²) trên mỗi cụm (k = số kỹ năng của cụm, vài chục): chấp nhận được ở quy mô hiện tại.
- Đợt 2026-12-08: API cặp dùng đúng snapshot của `skill-rates` (không còn "snapshot có cặp mới nhất"); snapshot công bố trước 0017 mà có ô entry đủ mẫu cho 404 `unknown_cell` cho tới khi `aggregate` chạy lại. `_entry_scanned` đọc một cột (không MAX), `skill_pairs` so `n_scanned` của cặp với `stat_skill_rates`.
- `tests/db` có nhiều assert head Alembic phải sửa mỗi lần thêm migration.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `tests/api/test_ad17_ordinal_allowlist.py` (thêm `LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi); `web/app/components/skill-profile/skill-profile-screen.tsx` (tác nhân web thêm liên kết "Xem từ Intern lên Lead"; phần còn lại không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/db/snapshot_store.py`, `haido_core/db/tables.py`, `haido_core/domain/envelope.py`, `haido_core/steps/aggregate.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#132, DEC-6): câu dẫn bỏ số, số tin sang ô số riêng `nText`: `web/lib/skill-pairs-view.ts`, `web/lib/level-ladder-view.ts`, `web/app/components/skill-pairs/skill-pairs-screen.tsx`, `web/app/components/level-ladder/level-ladder-screen.tsx`, `web/tests/helpers/dec6.ts`; test `web/tests/gh117-*`.
