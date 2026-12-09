# TDD: Thứ tự lộ trình qua phép 8

Theo `docs/templates/test-driven-tdd/test-driven-development.md`.

Lệnh:

```text
uv run pytest -q tests/api/test_gh213_order_path.py   (cần HAIDO_TEST_DATABASE_URL cho test API)
uv run pytest -q
uv run python tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24
```

## Các hành vi

1. Thứ tự trong chủ đề bằng đầu ra `order_path` (nút, cạnh, nhóm, tỷ lệ).
2. Đổi nhóm (θ) đổi thứ tự khi tỷ lệ giữ nguyên.
3. Cạnh thắng nhóm và tỷ lệ.
4. `company_specific` và nhóm ẩn là `rare`; tỷ lệ ẩn là 0.
5. Không còn `order_key` ở `learning_path`, `schemas.learning_path`, `advisor_service`.
6. Phép 8 đảo chủ đề hoặc từ chối thì `PathGraphError`.
7. API: hai θ đóng băng cho nhóm khác nhau, thứ tự response bằng `order_path` ở mỗi θ.
8. AC2: xáo đầu vào ra cùng thứ tự; hai `PYTHONHASHSEED` ra cùng thứ tự.

## RED (2026-12-01)

Chạy `tests/api/test_gh213_order_path.py` với code API ở HEAD (đã stash `haido_api/`): 4 failed, 6 passed. Đỏ: ánh xạ nhóm (`band_of` chưa có), không còn `order_key` (còn), hai test lỗi phép 8 (chưa gọi phép 8). Sáu test còn lại xanh vì khóa cũ cho cùng thứ tự với phép 8 trên dữ liệu trong chủ đề (không cạnh trong chủ đề); chúng canh hành vi khi nối phép 8 (xem mutant).

## GREEN (2026-12-01)

Sau khi nối phép 8: 10 passed.

## Mutant (đã khôi phục từng cái, `cmp` khớp)

| Mutant | Kết quả |
|---|---|
| `build_stages` xếp theo khóa riêng (core trước, còn lại theo tỷ lệ) | ban đầu sống sót; sau khi đặt a3 riêng công ty tỷ lệ 0.4 thì 1 failed |
| mỗi chủ đề xếp theo mã A-Z | 3 failed |
| chặng của mọi nút là 1 | 6 failed |

## Đợt review (2026-12-01)

Một reviewer (Sonnet): không có gì chặn; 166 test liên quan xanh. Một điểm sửa câu chữ: test API của AC1 chứng minh θ đổi nhóm và thứ tự bằng `order_path`, không chứng minh θ đổi thứ tự trong chủ đề (trên dữ liệu thật nhóm đơn điệu theo tỷ lệ nên không xảy ra). Đã ghi rõ trong `spec.md` (kịch bản 2 của US1 và mục Giới hạn). Không đổi code hay test, nên không có RED mới.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `tests/api/test_gh213_order_path.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.


## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: DEC-14 (người dùng quyết định 2026-12-05) bỏ bước giảng viên rà soát. `tests/api/test_gh213_order_path.py` dùng `load_paths()` thay `REVIEWED`. Hành vi `order_path` không đổi.

RED: 29 failed, 240 passed. GREEN: 269 passed trong cùng lệnh; xem `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor_service`, `check_gates`, `haido_api/learning_path.py`, `schemas/learning_path`, `stat_path.py`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
