# TDD: Cache response của API thị trường, xóa theo snapshot (#343)

**Lệnh test**:

```
HAIDO_TEST_DATABASE_URL=postgresql+psycopg://haido:haido_local@127.0.0.1:5433/haido_test \
  uv run pytest tests/api/test_gh343_cache_response.py -q
```

## Danh sách hành vi cần test

1. Lần hai lấy từ cache: `MISS` rồi `HIT`, cùng bytes và `content-type`, nguồn gọi một lần
2. Thứ tự tham số không tách khóa
3. Giá trị tham số khác là khóa khác
4. `version()` đổi thì request kế tiếp tính lại
5. Mỗi request đều hỏi `version()`
6. Không cache request có `have` hoặc `title` (3 URL)
7. Không giữ bản sao chức danh hay `have` trong khóa
8. Không cache lỗi: 404 `unknown_cell`, 404 `unknown_skill`, 422 (3 URL)
9. `version()` hỏng thì đi thẳng vào route, không header `x-cache`
10. Chỉ `GET /api/v1/*`
11. Trần số mục, bỏ theo LRU
12. Mặc định tắt; bật bằng `HAIDO_RESPONSE_CACHE=on`
13. `FakeMarket.version()` không đổi
14. `compose.prod.yml` bật; `compose.local.yml` không đặt; `compose.loadtest.yml` mặc định `on`, tắt được
15. `StatMarket.version()` chỉ đổi khi snapshot được chốt, không đổi khi mở snapshot mới (Postgres)
16. Snapshot mới được phục vụ ngay ở request kế tiếp, kiểm trên `market-overview` thật (Postgres)

## RED — Đợt 1 (2026-11-23)

Lần chạy đầu: lỗi lúc collect (`ModuleNotFoundError: No module named 'haido_api.response_cache'`).

Để RED đo ở mức hành vi, tạo `haido_api/response_cache.py` chỉ có hai hằng `CACHE_ENV`, `CACHE_HEADER`, chạy lại:

**7 fail, 14 error, 2 pass** (23 test).

- 14 error ở fixture `client`: `create_app()` chưa nhận `response_cache` (`TypeError`).
- 7 fail: `create_app()` chưa nhận `cache_max_entries`, chưa đọc `HAIDO_RESPONSE_CACHE`; `FakeMarket` và `StatMarket` chưa có `version()`; `compose.prod.yml` và `compose.loadtest.yml` chưa có biến.
- 2 pass vì hành vi vốn đã đúng: mặc định không có cache (`test_gh343_mac_dinh_tat`), `compose.local.yml` không đặt biến (`test_gh343_local_cua_ci_giu_mac_dinh`).

## GREEN — Đợt 1 (2026-11-23)

Lệnh: như trên.

Lần đầu: **22 pass, 1 fail**. `test_gh343_so_muc_co_tran` dùng `frontend`, `mobile`, nhưng fixture giả chỉ có `city_shares` cho 10 vai trò, nên hai URL đó trả 404 và không được lưu. Đây là lỗi của test, không phải của mã: test đổi sang `fullstack`, `security` và kiểm thêm status 200 trước khi xét LRU.

Lần hai: **23 pass, 0 fail** (2 test Postgres chạy thật, không skip).

`uv run ruff check .`: sạch, sau khi sắp lại import ở `main.py` và đổi `ResponseStore.keys()` thành `__iter__` (SIM118).

Toàn bộ: `uv run pytest -q` → **1845 pass, 0 fail** (chạy trước khi đổi `keys()` → `__iter__`; chạy lại `test_gh343_*`, `test_gh342_*`, `test_gh309_*` sau đó: 52 pass).

## Đo (2026-11-23)

Kết quả ở [ket-qua-do.md](ket-qua-do.md): 300 RPS giữ p95 < 200 ms (baseline 40). Script k6 của #342 thêm chỉ số `cache_hit`.

## Đợt #217 (2026-11-25): lộ trình học thành chủ đề

Lý do: sửa file mà issue này từng đụng (trong số `fake_market.py`, `docs/api/openapi.json`, `docs/api/envelope-meta.md`, `tools/gates/check_gates.py`, `web/lib/learning-path.ts`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/217-man-lo-trinh/tdd.md` đợt 4.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: sửa file mà issue này từng đụng (trong số `stat_market.py`, `check_gates.py`, `envelope-meta.md`, `compose.prod.yml`, test lộ trình): chỉ phần lộ trình học. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `deploy/compose.loadtest.yml`, `deploy/compose.prod.yml`, `haido_api/fake_market.py`, `haido_api/main.py`, `haido_api/market_source.py`, `haido_api/stat_market.py`.

**Hành vi của issue này**: không đổi; không AC nào của #343 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt #350 (2026-12-02)

Lý do: sửa `deploy/compose.prod.yml`: chỉ thêm `HAIDO_TRUSTED_PROXIES` cho trần lượt theo IP. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/350-cong-extract-duy-nhat/tdd.md`.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.loadtest.yml`, `deploy/compose.prod.yml`, `haido_api/fake_market.py`, `haido_api/market_source.py`, `haido_api/stat_market.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `deploy/compose.loadtest.yml` chỉ đổi dòng chú thích sang `tools/loadtest/README.md`; báo cáo đo tải dời sang `docs/reports/`, lệnh trong báo cáo dùng `tools/loadtest/k6`. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `haido_api/fake_market.py` (thêm `language_shares` cho bản giả); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`fake_market.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
