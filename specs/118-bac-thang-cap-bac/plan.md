# Implementation Plan: Bậc thang cấp bậc (#118)

**Input**: `specs/118-bac-thang-cap-bac/spec.md`

## Tóm tắt

API `GET /api/v1/level-ladder?role=` đọc `stat_cells` (số tin mỗi cấp từ `seniority_mix` của ô mọi cấp) và `stat_skill_rates` (tỷ lệ và `n_scanned` của từng ô cấp thô) của snapshot `skill-rates`, hoặc dữ liệu giả, qua một hàm dựng chung `build_level_ladder`: trạng thái bước theo `n_scanned` của hai cấp, kỹ năng có tỷ lệ tăng xếp theo mức tăng, cắt 5. Web thêm trang `/bac-thang-cap-bac` và một liên kết ở hồ sơ kỹ năng. Không bảng, không migration; AC4 (lương) chờ #136.

## File code

- Mới (Python): `haido_api/level_ladder.py` (`build_level_ladder`, `ladder_levels`, id ô).
- Sửa (Python): `haido_api/schemas/market.py` (`RISE_LIMIT`, `LadderLevel`, `LadderSkill`, `LadderStep`, `LevelLadderData`), `haido_api/market_source.py` (protocol `level_ladder`), `haido_api/fake_market.py`, `haido_api/stat_market.py` (`level_ladder`, `_ladder_cell`, `_ladder_rates`, `_ladder_scanned`), `haido_api/routes/market.py` (`/level-ladder`), `haido_api/fixtures/fake_market.json` (khóa `level_ladder`), `docs/api/openapi.json`, `docs/api/envelope-meta.md`.
- Mới (web, tác nhân web): `web/lib/level-ladder.ts` (kiểu, url, fetch, kết quả như `skill-pairs.ts`), `web/lib/level-ladder-view.ts` (chữ, không phép tính), `web/app/bac-thang-cap-bac/page.tsx`, `web/app/components/level-ladder/*`.
- Sửa (web): `web/app/components/skill-profile/skill-profile-screen.tsx` (liên kết "Xem từ Intern lên Lead"); đường `/api/*` của web nếu có danh sách đường cho phép.

## File test

- Mới (Python): `tests/api/test_gh118_level_ladder_builder.py`, `tests/api/test_gh118_level_ladder.py`, `tests/api/test_gh118_level_ladder_stat.py`, `tests/tools/test_gh118_ad7.py`.
- Sau review (2026-12-08): `haido_api/level_ladder.py` (cấp lạ bị bỏ và ghi cảnh báo, không ValueError), `web/lib/level-ladder-view.ts` (`name`, `suffix` của dòng kỹ năng), `web/app/components/level-ladder/level-ladder-screen.tsx` (`data-skill-name`), chú thích ở `web/lib/level-ladder.ts`; test thêm ở `test_gh118_level_ladder.py` (khóa, từ cấm, `LADDER_LEVELS`), `test_gh118_level_ladder_stat.py` (cấp lạ, thật = giả), `test_gh118_level_ladder_builder.py` (cấp lạ), `web/tests/gh118-*` (AC5 trừ tên kỹ năng).
- Sửa (Python): `tests/api/test_ad17_routes.py` (route và yêu cầu AD-17), `tests/api/test_ad17_meta_nguon_stat.py` (route thật; ô mọi cấp của seed có cơ cấu cấp), `tests/api/test_ad17_ordinal_allowlist.py` (`LadderLevel.count`, `LadderLevel.n_scanned`, `LevelLadderData.n_total`), `tests/api/test_ad17_web_fixtures.py` (hai fixture `level-ladder`).
- Mới (web): `web/tests/fixtures/level-ladder-backend.json`, `web/tests/fixtures/level-ladder-data_engineer.not-enough.json` (sinh từ API giả, đã có); `web/tests/gh118-*` (tác nhân web).

## Rủi ro

- Ô cấp thô chưa có hàng `stat_skill_rates` cho `n_scanned = 0`: cấp có tin mà chưa quét hiện "0/30", đúng sự thật dữ liệu.
- `n_scanned > count` là dữ liệu hỏng và làm route 500; chấp nhận như `skill-pairs` (không im lặng sửa).
- Thứ tự cấp lấy từ thứ tự của `[labels.level]`; đổi thứ tự trong cấu hình đổi thang (có test giữ thứ tự).
