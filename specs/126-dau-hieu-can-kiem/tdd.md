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
