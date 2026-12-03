# Tasks: Hình response chi tiết thành phố và số giả

**Input**: `specs/180-chi-tiet-thanh-pho/`

**Tests**: Viết trước theo `tdd.md`.

## Phase 1: Test

- [x] T001 `tests/api/test_fr34_city_detail.py`: hình, thứ tự, mẫu nhỏ, `entry_share`, `work_model` (đủ mẫu, dưới ngưỡng, chưa đo, lọc vai trò), mã ô, meta, 422, 404, schema bắt sai thứ tự và tổng
- [x] T002 `tests/api/test_ad17_routes.py` (`SAMPLE_QUERY`), `tests/api/test_ad17_meta_nguon_stat.py` (`REAL`), `tests/api/test_ad17_web_fixtures.py` (bốn fixture)
- [x] T003 `tests/deploy/test_gh180_city_detail_nguon_prod.py`; `web/tests/gh180-city-detail-client.test.ts`
- [x] T004 Chạy RED, ghi `tdd.md`

## Phase 2: Implementation

- [x] T005 `MeasureKind.WORK_MODEL_SHARE`, `WORK_MODEL_STATED`, `sample_n`
- [x] T006 Schema, `haido_api/city_detail.py`, `MarketReadModel.city_detail`
- [x] T007 Fixture `city_detail`, `FakeMarket.city_detail`, route, `SOURCE_ENV`, compose
- [x] T008 `create_app` ở các test cũ thêm `"city_detail"`
- [x] T009 `web/lib/city-detail.ts`, fixture web
- [x] T010 `docs/api/envelope-meta.md`, sinh lại `docs/api/openapi.json`
- [x] T011 Cập nhật `tdd.md` của các issue cũ có file chung
- [x] T012 Mutation (xem `tdd.md`)

## Phase 3: Đợt review (2026-12-03)

- [x] T013 Test trước, chạy RED: lưu ý cố định và `mostly_unstated`, ô thiếu, NULL một phần, bảo vệ AD-7, web, bản giả cho bản đồ
- [x] T014 `CityWorkModel.note` và `mostly_unstated`, `_entry_share` không ném lỗi khi thiếu ô, `check_against_meta` đòi `work_model_stated`, `city_detail_read.py`
- [x] T015 `web/lib/city-detail.ts`: `work_model_stated`, tổng bằng 1, `note`, `mostly_unstated`
- [x] T016 Bản giả `ho_chi_minh`, `remote`, `abroad`, `unknown`; sinh lại fixture web; `envelope-meta.md`, `openapi.json`
- [x] T017 Thay các dòng "Kiểm lại bằng ... xanh" của 31 `tdd.md` cũ bằng kết quả chạy thật (script)
