# TDD: Bỏ bước giảng viên rà soát nội dung lộ trình

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Lệnh (Postgres thật, cổng 5433):

```text
HAIDO_TEST_DATABASE_URL=... uv run pytest tests/api/test_gh371_noi_dung_lo_trinh.py tests/api/test_gh371_lo_trinh_demo.py tests/api/test_fr22_learning_path*.py tests/api/test_gh213_order_path.py tests/api/test_ad17_routes.py tests/api/test_ad17_meta_nguon_stat.py tests/tools/test_fr24_loi_dan_khong_so.py -q
```

## Các hành vi

1. File thật nạp được, đúng hai vai trò `backend` và `data_engineer`, không còn khóa `review`.
2. Vai trò không có `review` nạp được; còn `review` hay khóa lạ là `ValueError` nêu vai trò.
3. Mã kỹ năng ngoài từ vựng, lời dẫn rỗng, tài liệu thiếu `title`, `url` không https, kỹ năng của chủ đề không có nút: `ValueError` nêu vai trò và mã.
4. `StatMarket.learning_path`: vai trò trong file là `ready`, không có lưu ý `draft_path`; vai trò vắng vẫn `not_ready`.
5. App demo dùng `StatMarket` qua `load_sources()`.
6. Test của vai trò sẵn sàng đọc từ `load_paths()`, thêm vai trò không cần sửa test.

## RED (2026-12-05, chạy thật)

Test mới và test đã sửa viết trước, code còn nguyên: **29 failed, 240 passed** (269 test).
Lý do: file còn `review: null` nên `load_paths` không từ chối `review` hay khóa lạ, chưa có kiểm mã, lời dẫn, tài liệu, chủ đề thiếu nút; `StatMarket` còn đòi `review` nên backend và data_engineer trả `not_ready`; `DraftPathMarket` còn là lớp riêng của app demo; test fr22 đọc `load_paths` nhưng `RolePath` chưa bỏ `review` nên các so sánh `ready` đỏ.

## GREEN (2026-12-05)

- Cùng lệnh sau khi sửa code: **269 passed**.
- `uv run pytest -q` toàn bộ: 2551 passed, 2 failed. Hai test đỏ còn sót do #371 làm hành vi đổi: `tests/api/test_ad17_meta_nguon_stat.py::test_ad17_103_moi_route_co_so_nguon_stat_tra_data_va_meta` (mẫu `backend` nay là `ready` nên cần ô có số; đổi mẫu của `learning-path` sang `ai_ml` để vẫn kiểm `not_ready` đủ `meta`) và `tests/tools/test_fr24_loi_dan_khong_so.py::test_fr24_real_path_content_is_scanned_too` (fixture còn khóa `review`, cổng nay từ chối). Sau khi sửa, chạy lại hai file test đó: 65 passed.
- `uv run ruff check .`: All checks passed.
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 pass, 0 skipped, 0 failed.
- Không sửa file trong `web/` nên không chạy vitest.

## Đợt review (2026-12-05)

Lý do: review chỉ ra `load_paths` chưa kiểm toàn phần (`KeyError`/`TypeError` lọt qua, trong khi `advisor_service` chỉ bắt `(OSError, ValueError)`), `is_skill_code` chỉ kiểm định dạng, URL chỉ kiểm tiền tố, và một số test ghim danh sách vai trò hoặc dùng nhầm nội dung thật cho dữ liệu giả.

Đính chính đợt trước: hành vi 2 ("vai trò không có `review` nạp được") đã xanh ở RED không vì code mới. Test cũ nạp chính file thật (còn `review: null`) rồi chỉ so tên vai trò, nên không chứng minh gì về việc thiếu `review`. Nay test dựng nội dung chỉ có `skills` và `topics` rồi mới nạp (`test_gh371_vai_tro_chi_co_skills_va_topics_nap_duoc`).

Hành vi thêm:

7. Mọi hình dạng sai (gốc không là object, `roles` không là object, vai trò, node, chủ đề thiếu hay sai kiểu khóa) là `ValueError` nêu vai trò, không `KeyError`/`TypeError`.
8. Trùng mã kỹ năng, kỹ năng ở hai chủ đề, `requires` trỏ mã không có nút: `ValueError` nêu vai trò (và mã).
9. Mã đúng định dạng nhưng không có trong từ vựng (`khong_co_ma_nay`) bị từ chối.
10. URL `https://` và `https:// ` (không tên miền) bị từ chối.
11. Test không ghim danh sách vai trò: C1 (`backend`, `data_engineer`) giữ, mọi vai trò nội dung nằm trong `config/rules.toml`; test dữ liệu giả so với `fake_learning_path.json`; mẫu `not_ready` của ad17 chọn lúc chạy.
12. `StatMarket` `ready` cho từng vai trò nội dung ở `entry`, `junior`, `all`; `meta` của lộ trình `ready` có `snapshot_date` và ô.
13. Cổng FR-24 báo lỗi khi vai trò còn khóa `review` và nêu tên khóa.

### RED (chạy thật, code `stat_path.py` còn nguyên)

Các test mới và đã sửa chạy trước khi sửa code: **28 failed, 346 passed** (374 test).
- 26 test fail đúng lý do hành vi 7-10: `KeyError`/`TypeError`/`AttributeError` thay vì `ValueError` (hình dạng sai), trùng mã và `requires` hỏng không bị kiểm có nêu vai trò, `khong_co_ma_nay` nạp được vì `is_skill_code` chỉ kiểm định dạng, `https://` và `https:// ` qua được vì chỉ kiểm tiền tố.
- 2 test fail vì lỗi của chính test, sửa trước GREEN, không phải lỗi code: `test_ad17_103_moi_route_co_so_nguon_stat_tra_data_va_meta` (mẫu mới `NOT_READY_ROLE` chưa có ô, rồi gieo trùng khóa `ai_ml`/entry; về sau thiếu ô `all` nên `market-overview` ném `RuntimeError` vì entry nhiều tin hơn mọi cấp) và một test 404 theo cấp tôi viết sai tiền đề (cấp `junior` đọc ô `entry` theo nhóm cấp nên vẫn `ready`); test 404 đó bị bỏ.
- 346 test xanh: gồm các test đã xanh từ đợt trước và các test đổi tên, đổi cách ghim vai trò (không phụ thuộc code mới), cộng các ca hình dạng mà code cũ đã từ chối sẵn (vai trò không là object, khóa lạ).

### GREEN

- Sau khi sửa `stat_path.py` (kiểm hình dạng toàn phần, từ vựng qua `find_seed_skill`, URL qua `urlparse`, bọc `PathGraphError` thêm tên vai trò) và sửa hai lỗi test: lệnh tập trung cùng `tests/domain` cho **947 passed**.
- `uv run pytest -q` toàn bộ: **2591 passed**.
- `uv run ruff check .`: All checks passed (thêm `# noqa: TRY004` ở 6 chỗ, vì hợp đồng là `ValueError`).
- `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24`: 10 pass, 0 skipped, 0 failed.
- Đổi tên `test_fr22_learning_path_draft.py` thành `test_gh371_lo_trinh_demo.py`; đổi ghi chú `skills_seed.json` (không test nào gắn với nội dung hay hash của ghi chú; `test_gh278_vocab` chỉ so `version`).
- Giới hạn đã biết (tổ tiên không có hàng tỷ lệ thì 404) chỉ ghi vào spec, không đổi hành vi.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/market_source.py` (thêm phương thức `language_shares` vào giao diện); `haido_api/routes/market.py` (thêm route `/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_meta_nguon_stat.py`.
