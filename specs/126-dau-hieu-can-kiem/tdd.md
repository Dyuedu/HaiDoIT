# TDD: Dấu hiệu cần kiểm (#126; #244, #245, #246, #247)

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Lệnh:

```text
uv run --frozen pytest -q tests/api/test_fr31_gh126_posting_warnings.py
cd web && npx vitest run tests/fr31-gh126-warning-checklist.test.tsx
```

## Các hành vi

1. (AC1, #244) Bốn mục theo thứ tự; `present` true/false; `title_matches_level` null khi chức danh không nêu cấp hoặc cấp là `unknown`/`all`; nhóm `entry` so theo `level_groups`. Màn: "Có", "Không có", "Chưa rõ".
2. (AC2, #245) D5 khi chỉ có kênh cá nhân (có kênh công ty, hoặc không có kênh nào: không kích hoạt); D6 khi có trích dẫn phí (tối đa 5); D7 khi không nêu công ty. Màn trích `contact_quotes` theo `fact.channels` và `fee_mentions[0:quote_count]`.
3. (AC3, #246) Có `collected`: `collected_match` đúng hai số; D4 kích hoạt khi đăng lại ≥ 2 hoặc ≥ 30 snapshot (bốn ca biên). Màn: trang đăng, ngày thấy đầu, số lần đăng lại, số snapshot, link tin gốc.
4. (AC4, #246) Không khớp: D4 `not_evaluable` `not_in_data`; màn ghi đúng câu trung tính.
5. (AC5) Mỗi mục có sự kiện và "Tự kiểm lại."; không cụm cấm trong JSON, mã nguồn mô-đun, bản nhìn và HTML; câu không có chữ số (DEC-6); bộ quét bắt được cụm cấm kể cả viết hoa.
6. (AC6, #247) Cùng tin dán hai lần (ba tin mẫu) cho cùng JSON; cùng bản nhìn, cùng HTML.
7. D1, D3 `not_evaluable` khi chưa có số của ô; kích hoạt và không kích hoạt khi có; D3 `no_numeric_salary` khi lương chỉ "thỏa thuận"; D2 bốn ca ngưỡng; `not_ready` khi query thiếu sự kiện.

## Đợt #126 RED (2026-12-08, chạy thật)

Python: lần chạy đầu, mô-đun chưa có: 1 lỗi thu thập (`ModuleNotFoundError: haido_api.posting_warnings`). Thêm mô-đun khung (hàm ném `NotImplementedError`) rồi chạy lại: **34 failed, 1 passed** (35 test). 34 test gọi hàm chưa làm nên `NotImplementedError`; test qua duy nhất là `test_fr31_gh247_ac5_bo_quet_bat_duoc_cum_cam` vì nó chỉ kiểm bộ quét nằm trong chính file test.

Web: lần chạy đầu `Failed to resolve import "@/app/components/soi-tin/warning-checklist"` (0 test chạy). Thêm module và component khung (ném lỗi "chưa làm"): **12 failed / 12**.

## Đợt #126 GREEN (2026-12-08)

- Python: **35 passed**. `ruff check` sạch trên hai file mới (lỗi ruff còn lại của repo ở file của người khác đang làm song song: `posting_match.py`, `percentiles.py`, `test_fr30_gh125_*`, `test_ad17_web_fixtures.py`, `test_ad26_gh105_*`).
- Web: **12 passed**. Cùng các file test Soi tin có sẵn (`fr30-fr31-posting-ready`, `gh237-soi-tin-view`, `gh233-gh236-gh237-soi-tin-screen`): 4 file, tất cả xanh. `tsc --noEmit` sạch; `eslint` sạch trên ba file mới.
- Lần chạy cổng đầu sau GREEN: FR-25/31/47 **FAIL** vì danh sách cụm cấm nằm trong `web/lib/posting-signals.ts` (cổng quét mã sản phẩm). Chuyển danh sách và bộ quét vào file test, chạy lại: cổng FR-25/31/47 PASS, test web vẫn 12 passed.
- `tests/api/test_fr28_posting_check.py` và `test_fr30_fr31_posting_ready_shapes.py` có 3 test đỏ ở thời điểm chạy, do `fake_market.py` (#125, người khác) đã trả `market` `ready`; không liên quan file của lát này.

- Đợt 2026-12-08 (#124 AC4): ghép vào màn Soi tin; `warnings` của `posting-check` dựng bằng `posting_warnings.build_warnings` ở cả nguồn giả và `stat`; mục chờ "đang hoàn thiện" bỏ khỏi `posting-view.ts`. Xem `specs/124-soi-tin-chi-xem-so-sanh/`.

- Đợt 2026-12-08 (#387, #388, #389): #388 đổi cách trình bày: dấu hiệu kích hoạt đứng đầu, chi tiết có gộp một dòng mở được, dấu hiệu không kích hoạt / chưa đánh giá được gộp một dòng; `WarningView.unrated` thay bằng `others`, thêm `missing`, `present`. AC1 (mỗi mục vẫn đánh dấu Có / Không có / Chưa rõ) và AC5 vẫn đúng; test web sửa theo hình mới.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). D1, D3 nay nhận số của ô (P90, P75 số kỹ năng, P25 lương qua `haido_api/posting_market_signs.py`) ở cả hai nguồn, đúng như quy tắc "thiếu số của ô thì `not_enough_data`" (quy tắc không đổi; chỉ là số của ô đã có). Ở nguồn `stat`, D3 vẫn `not_enough_data` khi ô chưa có 30 tin có lương (kho chưa lưu lương). Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/posting_match.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi thay đổi nhưng quy tắc và AC không đổi: số P25 lương của ô cho D3 nay có khi ô có từ 30 cụm ghi lương (lương đã giải ở `ingest`, #191), nên D3 ở nguồn `stat` có thể đánh giá được thay vì luôn `not_enough_data` vì thiếu lương. Test: `tests/steps/test_gh191_market_salary_end_to_end.py`. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: trần lương của tin cho D3 phải cùng luật mỗi tin của DEC-10 như mẫu thị trường ("Tới X" là 0,9X, hệ số từ cấu hình).

RED: `tests/api/test_gh191_soi_tin_pay.py::test_gh191_d3_tran_cua_toi_x_la_0_9x` đỏ (trần là X, `market_sign_inputs` chưa nhận `upto_factor`); nằm trong **8 fail** của tệp. GREEN: xem `specs/191-luong-theo-cap/tdd.md`.

## Đợt 2026-12-10, vòng sửa review (#191)

Lý do: người dùng quyết 2026-12-10 rằng tin dán rút về MỘT giá trị so sánh (trung điểm của khoảng, "Từ A" là A, "Tới X" và "0 - X" là X x `upto_factor`) và `market.salary.compared_vnd_month` đưa giá trị ấy; D3 bắn theo giá trị so, dữ kiện D3 thêm `compared_vnd_month`, nhãn D3 tách "Lương cao nhất tin ghi" và "Mức lương dùng để so". RED/GREEN và số test ở `specs/191-luong-theo-cap/tdd.md` (đợt 2026-12-10, vòng sửa review): API **1821 passed**, web **859 passed**. Kiểm AC của issue này trước khi sửa: không AC nào đổi.

## Đợt 2026-12-10 (#132)

File chung `web/lib/level-ladder-view.ts` và `web/app/components/level-ladder/level-ladder-screen.tsx` đổi câu dẫn (số tin sang ô số riêng, DEC-6); hành vi của issue này không đổi, test của issue này vẫn xanh (web 861 passed).
