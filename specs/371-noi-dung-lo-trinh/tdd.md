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

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Lệnh: `uv run pytest -q tests/api/test_gh121_tai_lieu_lo_trinh.py tests/api/test_gh371_noi_dung_lo_trinh.py tests/api/test_fr22_learning_path.py tests/api/test_fr22_learning_path_graph.py tests/api/test_fr23_blurbs.py tests/api/test_gh213_order_path.py tests/api/test_gh371_lo_trinh_demo.py tests/tools/test_fr24_loi_dan_khong_so.py` (Postgres thử trên cổng 5433) và `npx vitest run tests/gh121-tai-lieu-lo-trinh.test.tsx tests/fr22-lo-trinh-hoc.test.tsx tests/fr22-learning-path-fixture.test.ts tests/advisor-cv-roadmap.test.tsx` trong `web/`.

Hành vi (test nằm trong tên): nạp `resources` và mọi luật kiểm; `resource_domains` và khớp tên miền phụ, không khớp đuôi chuỗi; schema `PathResource.kind/cost`, `PathSkill.resources`, `LearningPathData.not_on_path`; thứ tự và ô ẩn của `not_on_path` ở `ready()`, bản giả và so với `skill-rates`; web gom nhóm, nhãn, câu, kiểm hợp đồng.

RED (chạy thật 2026-12-07, test mới và test cũ đã sửa sang hình mới, trên code chưa sửa): Python 103 failed, 222 passed trong 8 file (gồm 35 trong file mới: các ca "từ chối" đỏ vì mã cũ cũng ném `ValueError` nên một số xanh sớm; ca nhận hợp lệ, schema, `not_on_path`, bản giả đều đỏ). Web 46 failed, 47 passed trong 4 file (đỏ vì fixture mới có `resources` mà web cũ đòi `resource`, và chưa có nhóm, nhãn, câu).

GREEN (đo ngày 2026-12-07, sửa lại cho đúng): cùng lệnh, file mới `test_gh121_tai_lieu_lo_trinh.py` 85 passed; web `npx vitest run` 700 passed (55 file). File nội dung `haido_api/content/learning_path.json` ĐÃ được viết lại trong thay đổi này (bản ghi trước đó nói là chưa viết lại là sai): thêm `resource_domains`, `resources` trên mọi nút và 42 nút mới (34 của backend, 8 của data_engineer) chọn từ tỷ lệ kỹ năng theo cấp của snapshot prod 2026-12-07. Cả bộ chạy trên đúng file thật, không còn bản chuyển tạm: `uv run pytest -q tests/api` 1403 passed, `uv run pytest -q --ignore=tests/api` 1596 passed, web `npx vitest run` 700 passed (số đo trước các sửa review ghi ở `specs/371-noi-dung-lo-trinh/tdd.md`, đợt 2026-12-07 sửa review). Nói rõ về các ca "từ chối": các ca `load_paths` từ chối và `PathSkill` từ chối đã xanh trước khi đổi code, vì mã cũ từ chối hình mới bằng lý do khác (khóa lạ `resources`, thiếu `resource`), nên chúng chưa chứng minh luật mới; chỉ các ca nhận hợp lệ, schema nhận, `not_on_path` và bản giả đỏ vì đúng hành vi mới.

## Đợt 2026-12-07 (viết lại nội dung và sửa theo review của #121)

Lý do: (1) file nội dung `haido_api/content/learning_path.json` được viết lại theo hình `resources` (xem sửa ở các đợt trên); (2) review của #121 yêu cầu luật URL dùng chung (`haido_core/domain/resource_url.py`), `resource_domains` chặt hơn, luồng CV theo cùng luật, `not_on_path` = nội dung chưa phủ trừ kỹ năng đã có, chuyển hai ORM khỏi chủ đề `choose_one`, vài sửa web, hoàn lại phần đổi không liên quan ở `tools/gates/check_gates.py`. Các AC trên GitHub (#121 AC4, #371 hàng bảng và AC2, #218 tiêu đề) được người dùng sửa ngày 2026-12-07; phiên chính cập nhật GitHub.

Lệnh: `uv run pytest -q tests/core/test_gh121_advisor_resources.py tests/api/test_gh121_tai_lieu_lo_trinh.py tests/api/test_advisor_roadmap.py` (Postgres thử cổng 5433) và `npx vitest run tests/gh121-tai-lieu-lo-trinh.test.tsx` trong `web/`.

Hành vi (test nằm trong tên): URL có `\`, `@`, khoảng trắng, cổng bị từ chối ở loader và schema; trùng sau chuẩn hóa (tên miền hoa, `/` cuối, fragment) bị từ chối, khác query không trùng, fragment được giữ; `resource_domains` là hậu tố dùng chung hay đuôi cấp hai quốc gia bị từ chối, tên miền cụ thể nạp được, file thật không có mục dùng chung hay mục thừa; luồng CV: nội dung hợp lệ dùng nguyên, nội dung sai thì dùng dự phòng không lỗi, nút của vai trò thắng, URL mô hình ngoài danh sách hay sai cú pháp bị bỏ, URL mô hình trùng URL dự phòng không gây lỗi trùng, dự phòng đủ hai mục, tiêu đề cắt ở 120, không đọc khóa `resource` cũ; `not_on_path` trừ `have` ở luồng thống kê và luồng CV (kể cả ca kế hoạch bị tỉa); bản giả thiếu hai nút ra `not_on_path` không rỗng đúng thứ tự và khớp fixture web; ORM không còn trong chủ đề `choose_one`; web từ chối URL có `\` hay `@`, `resources` sai thứ tự loại, `not_ready` kèm `not_on_path`, liên kết dài có `break-words min-w-0`, khóa React chuẩn hóa, fixture có `not_on_path` dựng câu.

RED (chạy thật 2026-12-07 trên code chưa sửa, sau khi viết test): ba file Python ở lệnh trên: 45 failed, 100 passed, 20 errors. 20 errors là toàn bộ test của file mới `test_gh121_advisor_resources.py`: fixture của file đó đặt `advisor._curated_domains` mà hàm này chưa tồn tại, nên lỗi ở dựng fixture chứ chưa phải vì hành vi sai từng ca (lý do yếu hơn failed thật). 45 failed: schema và loader với URL xấu hoặc trùng (không phải mọi ca đỏ: ca `@` ở loader xanh sớm vì tên miền `evil.com` vốn không có trong danh sách), `resource_domains` dùng chung, file thật còn mục dùng chung, `not_on_path` trừ `have`, hai ca luồng CV, bản giả thiếu nút. Hai điều chỉnh sau lần RED đầu, ghi cho trung thực: ca bản giả thiếu nút ban đầu bỏ `docker` và `redis` nên đỏ vì lý do khác (bỏ `docker` làm `linux` mất vai trò nền tảng, ô không còn phủ), nên đổi sang bỏ `mysql` và `redis`; ca CV thêm văn bản CV dài hơn 30 ký tự (đỏ lần đầu vì `cv_unreadable`). Ca chủ đề ORM đo riêng bằng cách đặt tạm hai kỹ năng về chủ đề cũ: 1 failed; trả lại file: 1 passed. Ca so bản giả với fixture web `learning-path-backend.not-on-path.json` đỏ vì chưa có file (`FileNotFoundError`), rồi sinh file từ API giả. Web `gh121-tai-lieu-lo-trinh.test.tsx`: 7 failed, 18 passed trong 25 (URL `\`, URL `@`, hai ca thứ tự loại, `not_ready` kèm `not_on_path`, `break-words`, `resourceKey`). Hai ca web của luồng CV (`isAdvisorRoadmapEnvelope`) viết sau khi sửa `advisor-roadmap.ts`, không có RED riêng.

GREEN (cùng ngày, trên file nội dung thật): `uv run pytest -q tests/api` 1461 passed; `uv run pytest -q --ignore=tests/api` 1616 passed (270 ở `tests/steps tests/db`, 1346 ở phần còn lại; chia hai lần vì quá 10 phút); web `npx vitest run` 711 passed (55 file); `npx tsc --noEmit` và `npm run lint` sạch; `uv run ruff check` sạch; `tools/gates/check_gates.py` 10 pass. Số đo trước các sửa review của đợt này: tests/api 1403 passed, phần còn lại 1596 passed, web 700 passed. `docs/api/openapi.json` sinh lại bằng `HAIDO_UPDATE_OPENAPI=1`; fixture web `learning-path-*.json` sinh lại từ API giả (URL bài Wikipedia thật thay cho `Special:Search`; hai tài liệu `learn` của `etl` và `data_warehouse` trùng URL `overview` được đổi sang trang Microsoft Learn).

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả); `haido_api/market_source.py` (thêm phương thức `skill_pairs` vào giao diện); `haido_api/routes/market.py` (thêm route `/skill-pairs`); `haido_api/stat_market.py` (thêm `skill_pairs` đọc `stat_skill_pairs`) | file test: `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/skill-pairs` và một hàng cặp vào dữ liệu mẫu)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả); `haido_api/market_source.py` (thêm phương thức `level_ladder` vào giao diện); `haido_api/routes/market.py` (thêm route `/level-ladder`); `haido_api/stat_market.py` (thêm `level_ladder` và ba hàm đọc `_ladder_*`, đọc `stat_cells` và `stat_skill_rates`); `tests/api/test_ad17_meta_nguon_stat.py` (thêm `/api/v1/level-ladder`; ô mọi cấp của dữ liệu mẫu có cơ cấu cấp). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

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

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).

Đợt 2026-12-10 (#340, #348): từ vựng đổi phiên bản (`seed-2026-12-10`, 273 mã; `skills_excluded.json` 420 dòng; fixture `skills.json` và `posting-read-*.json` sinh lại); hành vi của issue này không đổi. Xem `specs/340-lanh-dao-khong-phai-ban-lanh-dao/` và `specs/348-ma-ky-nang-sau-278/`.
