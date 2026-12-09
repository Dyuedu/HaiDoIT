# Implementation Plan: Hình response chi tiết thành phố và số giả

**Branch**: `gh-180-chi-tiet-thanh-pho` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

## Summary

Thêm route `city-detail` với schema `CityDetailData`, hàm dựng chung `build_city_detail` (đầu vào là số đếm thô của ô, đầu ra là `data` và `meta.cells`), nguồn giả đọc `city_detail` của fixture, và kind `work_model_share` cho phần kiểu làm việc. #181 gắn nguồn thật vào cùng hàm.

## Technical Context

**Language/Version**: Python 3.13, FastAPI, Pydantic 2; web TypeScript.

**Testing**: `uv run pytest tests/api/test_fr34_city_detail.py tests/api/test_ad17_routes.py tests/api/test_ad17_web_fixtures.py tests/deploy -q`; toàn bộ `uv run pytest -q`; trong `web/`: `npx vitest run`.

**Constraints**: AD-5 (route không tính), AD-7, AD-17 (mọi số là `Stat`, cỡ mẫu ở `meta`), NFR-8 (mẫu nhỏ), FR-30 (chỉ đếm tin có trường).

## Project Structure

```text
haido_api/city_detail.py                          # mới: CityCell, build_city_detail, cell_id
haido_api/schemas/market.py                       # CityDetailData, CityDetailRoleRow, CityEntryShare, CityWorkModel
haido_api/market_source.py                        # MarketReadModel.city_detail
haido_api/fake_market.py                          # FakeMarket.city_detail
haido_api/fixtures/fake_market.json               # mục city_detail
haido_api/routes/market.py                        # route, SOURCE_ENV["city_detail"], CityCode, RoleCode
haido_api/stat_market.py                          # chỉ docstring ở #180; số thật ở #181
haido_api/city_detail_read.py                     # #181: nơi duy nhất đọc bốn cột kiểu làm việc (AD-7)
haido_core/domain/display_policy.py               # MeasureKind.WORK_MODEL_SHARE
haido_core/domain/envelope.py                     # WORK_MODEL_STATED, sample_n, _RATIO_KINDS
deploy/compose.prod.yml, compose.demo.yml, compose.loadtest.yml   # HAIDO_MARKET_SOURCE_CITY_DETAIL: stat
docs/api/envelope-meta.md, docs/api/openapi.json  # tài liệu, sinh lại
web/lib/city-detail.ts, web/lib/city-shares.ts    # kiểu, bộ kiểm, hàm gọi; MeasureKind thêm work_model_share
web/tests/fixtures/city-detail-*.json             # tám fixture (thêm ho_chi_minh, remote, abroad, unknown)
tests/tools/test_gh164_ad7_work_model.py          # chỉ cho city_detail_read.py; cấm sum/count/group by cạnh bốn cột
tests/tools/test_gh180_spec_records.py            # tdd.md không còn dòng xanh thiếu số đếm
web/tests/gh180-city-detail-client.test.ts        # vitest
tests/api/test_fr34_city_detail.py                # mới
tests/api/test_ad17_routes.py                     # SAMPLE_QUERY, create_app
tests/api/test_ad17_meta_nguon_stat.py            # REAL
tests/api/test_ad17_web_fixtures.py               # fixture city-detail
tests/deploy/test_gh180_city_detail_nguon_prod.py # mới
tests/api/test_*.py, tests/steps/test_*.py        # create_app thêm "city_detail" (như #230)
```

**Structure Decision**: Một hàm dựng cho cả hai nguồn để hình, thứ tự và luật hiển thị không lệch. Kind mới thay vì mở số đứng riêng: Envelope chỉ biết `sample_n` theo kind, nên cỡ mẫu `work_model_stated` cần một kind của nó.

## Complexity Tracking

- Nhiều file thuộc issue cũ: xem mục "Các issue cũ" trong `tdd.md`; mỗi issue có `specs/` được thêm một dòng đợt 2026-12-03.

## Đợt (2026-12-04): gọn gốc repo của #369

`tests/tools/test_gh164_ad7_work_model.py` bỏ `haido_pipeline` khỏi danh sách thư mục quét, vì #369 xoá thư mục đó. Phạm vi kiểm AD-7 không đổi (thư mục đã rỗng). Không đổi hành vi hay AC của issue này.

> Đợt 2026-12-07 (#115, review fixes): trong số các file issue này từng đụng (theo plan, tasks hoặc `git log`), #115 sửa: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/fixtures/fake_market.json` (thêm khối `language_shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/schemas/market.py` (thêm schema ngoại ngữ); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`); `haido_core/domain/display_policy.py` (thêm kiểu số `language_share`); `haido_core/domain/envelope.py` (thêm khóa `language_scanned` của `n_by_measure`); `web/lib/city-shares.ts` (thêm `language_share` vào `MeasureKind`). Test riêng của issue này (file do issue này thêm) không đổi. Test dùng chung mà issue này từng đụng và #115 đổi: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/language-shares` vào danh sách route và một hàng ngoại ngữ vào dữ liệu mẫu); `tests/api/test_ad17_routes.py` (thêm `/api/v1/language-shares` vào danh sách route và sửa cách lấy mẫu số theo kiểu số); `tests/api/test_ad17_web_fixtures.py` (thêm test fixture web của `language-shares`); `tests/domain/test_ad17_display_policy.py` (thêm `LANGUAGE_SHARE` vào bảng trạng thái hiển thị). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117): #117 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `skill_pairs` và cập nhật `_note`); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/schemas/market.py` (thêm schema `SkillPairsData`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`); `haido_core/domain/display_policy.py` (thêm loại `pair_share`); `haido_core/domain/envelope.py` (`pair_share` là loại tỷ lệ có mẫu `skill_count`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu); `tests/api/test_ad17_routes.py` (thêm `/api/v1/skill-pairs` vào danh sách route và mẫu cỡ riêng của `pair_share`); `tests/domain/test_ad17_display_policy.py` (thêm `pair_share` vào bảng dưới ngưỡng). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, web): #117 sửa file web mà issue này từng đụng (theo plan, tasks hoặc `git log`): `web/lib/city-shares.ts` (thêm `"pair_share"` vào `MeasureKind` (chỉ thêm)). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#117, fixture web): #117 sửa thêm file test mà issue này từng đụng: `tests/api/test_ad17_web_fixtures.py` (thêm bốn ca `skill-pairs` so fixture của web với response của API giả; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

> Đợt 2026-12-08 (#118): #118 sửa các file mà issue này từng đụng (theo plan, tasks hoặc `git log`), chỉ thêm: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/fixtures/fake_market.json` (thêm khóa `level_ladder`); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/schemas/market.py` (thêm schema `LevelLadderData` và `RISE_LIMIT`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp); `tests/api/test_ad17_routes.py` (thêm `/api/v1/level-ladder` vào danh sách route và yêu cầu AD-17); `tests/api/test_ad17_web_fixtures.py` (thêm hai ca `level-ladder`; các ca cũ không đổi). Danh sách file và task của kế hoạch này không đổi.

## Đợt 2026-12-09 (#191)

Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/fixtures/fake_market.json`, `haido_api/schemas/market.py`, `haido_api/stat_market.py`, `haido_core/domain/envelope.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.

- Đợt 2026-12-10 (#191): file chung được sửa cho lương theo DEC-10 ở Soi tin (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`); kế hoạch của issue này không đổi. Xem `specs/191-luong-theo-cap/plan.md`.
