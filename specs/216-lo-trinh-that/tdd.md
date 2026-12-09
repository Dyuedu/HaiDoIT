# TDD: API trả lộ trình đã xếp kèm tỷ lệ của từng kỹ năng

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Lệnh (Postgres thật):

```text
HAIDO_TEST_DATABASE_URL=... uv run pytest -q tests/api/test_fr22_learning_path_stat.py tests/api/test_fr22_learning_path_draft.py
```

## Các hành vi

1. Chưa rà soát, không có nội dung, hay không có tin: 200 `not_ready` ở mọi cấp, đủ `meta`.
2. Vai trò lạ 404 kèm ngày; chưa có snapshot 404 không ngày.
3. Đã rà soát: `ready`, tỷ lệ, nhóm, ô, ngày bằng `skill-rates`; cốt lõi trước thường gặp; không lưu ý nháp; chỉ đọc `stat_*`.
4. Dấu rà soát sai là lỗi lúc nạp; đã rà soát thì phải có biên bản trong `docs/`; đồ thị hỏng là lỗi lúc nạp.
5. Cổng FR-24 quét `haido_api/content/learning_path.json`.

## RED (2026-11-25)

Bốn file test → 1 failed, 144 passed, 2 errors (`haido_api.stat_path` chưa có; cổng FR-24 chưa quét đường dẫn mới).

## GREEN (2026-11-25)

- Bảy nhóm test liên quan → 314 passed.
- Lượt toàn bộ đầu: 1 failed, 1899 passed. Test đỏ là test của #103 ghi "`learning-path` nguồn `stat` trả 404"; AC của #103 vẫn đúng, test và spec của #103 được cập nhật.
- Lượt toàn bộ cuối: 1901 passed; `ruff check .` sạch; `check_gates.py` 10 pass; `npx vitest run` 442 passed (web không đổi).
- Image thật, snapshot 2026-11-25: `main:app` mọi nguồn `stat` trả `not_ready` cho backend, data_engineer, frontend, 404 cho mã lạ; app demo trả Backend 50 kỹ năng, 16 chặng, có lưu ý `draft_path`.

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr22_learning_path_draft.py`, `tests/api/test_fr22_learning_path_stat.py`.

**Hành vi của issue này**: không đổi; không AC nào của #216 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt sửa 2026-12-01 (#213, thứ tự lộ trình qua phép 8)

**Vì sao sửa**: #213 bỏ `order_key` và cho `build_stages`, validator `LearningPathData` và `advisor_service` gọi phép 8 `order_path`. Hành vi của issue này không đổi (thứ tự trong chặng vẫn theo FR-22, không AC nào đúng khác đi, hình response giữ nguyên). RED/GREEN: không có test cũ nào đỏ; test mới ở `specs/213-thu-tu-lo-trinh/tdd.md`.

## Đợt #350 (2026-12-02)

Lý do: sửa `deploy/compose.prod.yml`: chỉ thêm `HAIDO_TRUSTED_PROXIES` cho trần lượt theo IP. Hành vi và AC của issue này không đổi.

RED và GREEN: `specs/350-cong-extract-duy-nhat/tdd.md`.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.prod.yml`, `docs/api/envelope-meta.md`, `haido_api/stat_market.py`, `tests/api/test_ad17_meta_nguon_stat.py`, `tests/api/test_fr22_learning_path_draft.py`, `tests/api/test_fr22_learning_path_stat.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `tools/gates/check_gates.py`: gate AD-1 bỏ hai luật về `haido_pipeline` (package rỗng đã xóa); bỏ `_bmad-output` khỏi danh sách thư mục bỏ qua của AD-2. Luật cho `haido_core`, `haido_api`, `web` không đổi. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: DEC-14 (người dùng quyết định 2026-12-05) bỏ bước giảng viên rà soát. Bỏ cổng rà soát theo DEC-14: các test `review` (`test_gh96_*`), `DRAFT_NOTE` và `DraftPathMarket` bị xóa hoặc viết lại; test mới `test_gh371_*` ở `tests/api/test_gh371_noi_dung_lo_trinh.py`.

RED: 29 failed, 240 passed. GREEN: 269 passed trong cùng lệnh; xem `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `haido_api/stat_market.py` (thêm `language_shares` đọc `stat_language_shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

Test dùng chung mà issue này từng đụng và #115 đổi (RED/GREEN của chúng ghi ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`, không tính cho issue này): `tests/api/test_ad17_meta_nguon_stat.py`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Lệnh: `uv run pytest -q tests/api/test_gh121_tai_lieu_lo_trinh.py tests/api/test_gh371_noi_dung_lo_trinh.py tests/api/test_fr22_learning_path.py tests/api/test_fr22_learning_path_graph.py tests/api/test_fr23_blurbs.py tests/api/test_gh213_order_path.py tests/api/test_gh371_lo_trinh_demo.py tests/tools/test_fr24_loi_dan_khong_so.py` (Postgres thử trên cổng 5433) và `npx vitest run tests/gh121-tai-lieu-lo-trinh.test.tsx tests/fr22-lo-trinh-hoc.test.tsx tests/fr22-learning-path-fixture.test.ts tests/advisor-cv-roadmap.test.tsx` trong `web/`.

Hành vi (test nằm trong tên): nạp `resources` và mọi luật kiểm; `resource_domains` và khớp tên miền phụ, không khớp đuôi chuỗi; schema `PathResource.kind/cost`, `PathSkill.resources`, `LearningPathData.not_on_path`; thứ tự và ô ẩn của `not_on_path` ở `ready()`, bản giả và so với `skill-rates`; web gom nhóm, nhãn, câu, kiểm hợp đồng.

RED (chạy thật 2026-12-07, test mới và test cũ đã sửa sang hình mới, trên code chưa sửa): Python 103 failed, 222 passed trong 8 file (gồm 35 trong file mới: các ca "từ chối" đỏ vì mã cũ cũng ném `ValueError` nên một số xanh sớm; ca nhận hợp lệ, schema, `not_on_path`, bản giả đều đỏ). Web 46 failed, 47 passed trong 4 file (đỏ vì fixture mới có `resources` mà web cũ đòi `resource`, và chưa có nhóm, nhãn, câu).

GREEN (đo ngày 2026-12-07, sửa lại cho đúng): cùng lệnh, file mới `test_gh121_tai_lieu_lo_trinh.py` 85 passed; web `npx vitest run` 700 passed (55 file). File nội dung `haido_api/content/learning_path.json` ĐÃ được viết lại trong thay đổi này (bản ghi trước đó nói là chưa viết lại là sai): thêm `resource_domains`, `resources` trên mọi nút và 42 nút mới (34 của backend, 8 của data_engineer) chọn từ tỷ lệ kỹ năng theo cấp của snapshot prod 2026-12-07. Cả bộ chạy trên đúng file thật, không còn bản chuyển tạm: `uv run pytest -q tests/api` 1403 passed, `uv run pytest -q --ignore=tests/api` 1596 passed, web `npx vitest run` 700 passed (số đo trước các sửa review ghi ở `specs/371-noi-dung-lo-trinh/tdd.md`, đợt 2026-12-07 sửa review). Nói rõ về các ca "từ chối": các ca `load_paths` từ chối và `PathSkill` từ chối đã xanh trước khi đổi code, vì mã cũ từ chối hình mới bằng lý do khác (khóa lạ `resources`, thiếu `resource`), nên chúng chưa chứng minh luật mới; chỉ các ca nhận hợp lệ, schema nhận, `not_on_path` và bản giả đỏ vì đúng hành vi mới.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
