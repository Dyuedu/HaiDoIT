# TDD: Màn lộ trình học theo chặng

Theo `docs/templates/test-driven-tdd/test-driven-development.md`. Test thay `fetch` bằng fixture `web/tests/fixtures/learning-path-*.json` (response của API giả, khóa bằng `tests/api/test_ad17_web_fixtures.py`), không gọi mạng. Chạy từ PowerShell.

Lệnh:

```text
cd web && npx vitest run tests/fr22-lo-trinh-hoc.test.tsx
```

## Các hành vi

1. Chặng, thứ tự, nút, nền tảng, quay về, chưa đủ dữ liệu, khung nguồn, câu không số; luôn hỏi `entry`.
2. Đánh dấu và bỏ đánh dấu; chặng sau lên thay; có hết; số là của API; không nhảy khi tải lại; giữ vai trò và cấp đã lưu.
3. Ngăn chi tiết: nội dung, chuyển kỹ năng, Escape và Đóng, focus, không gọi API, `?skill=`, URL.
4. Chọn vai trò, vai trò đã lưu, mã lạ; `not_ready`; 404; mạng hỏng.
5. Đường nối `aria-hidden` và chỉ hiện từ `lg`; mỗi kỹ năng một nút; `connectorPath`; chia hai bên giữ thứ tự.
6. Envelope sai hợp đồng thì không đọc được.

## RED (2026-11-25)

- `npx vitest run tests/fr22-lo-trinh-hoc.test.tsx` → 1 file failed, không test nào chạy: `Failed to resolve import "@/lib/learning-path-view"` (chưa có).
- Trong lúc viết màn sửa một test: fixture `backend.intern` có `level = intern` mà màn hỏi `entry`; test đặt lại `level` cho đúng hợp đồng (API trả lại cấp đã hỏi).

## GREEN (2026-11-25)

- Ba file `fr22-lo-trinh-hoc`, `fr22-mo-lo-trinh-tu-ky-nang`, `fr22-learning-path-fixture` → 66 passed, 2 failed: hai test trang giữ chỗ của #153, hết đúng từ issue này. Thay bằng test của màn thật (bỏ bốn test trang giữ chỗ, thêm bốn).
- `npx vitest run` → 34 files, 431 passed.

## Đợt 2 (2026-11-25): sau khi xem ảnh chụp màn

Lý do: Data Engineer không có tỷ lệ nào mà vẫn ghi "Tính trên 22 tin"; chặng chỉ có một nhóm dồn hết về bên phải.

- RED: `npx vitest run tests/fr22-lo-trinh-hoc.test.tsx` → 2 failed, 45 passed (còn câu "Tính trên"; các chặng không so le).
- GREEN: `npx vitest run` → 34 files, 432 passed; `npx tsc --noEmit`, `npm run lint` thoát 0.
- Sửa kèm, không có test tự động (jsdom không có layout): cuộn kỹ năng mở sẵn lên đầu màn để ngăn ở đáy điện thoại không che.

## Kiểm tra chung (2026-11-25)

- `npm run build`: lượt đầu biên dịch xong và in đủ route nhưng thoát 1 vì Next.js 16.4.4 báo phiên bản có lỗ hổng bảo mật đã biết (`SecurityFatalError`); chạy lại thoát 0, kèm cảnh báo đó. Không nâng phiên bản trong issue này.
- `uv run pytest -q` → 1499 passed, 346 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.
- Chrome headless trên `next start` với API local (nguồn giả):
  - 360×740 (backend, backend có ngăn mở, qa): không cuộn ngang (360/360), không đường nối nào hiện, không ô bấm nào dưới 44px, không chữ bị cắt.
  - 1024×800 và 1280×900: có đường nối (backend 5 khung, data_engineer 3 khung), không cuộn ngang.

## Đợt 3 (2026-11-25): demo bằng snapshot thật

Lý do: demo `/co-van` bằng số thật trước khi #216 xong. Lệnh: `HAIDO_TEST_DATABASE_URL=... uv run pytest -q tests/api/test_fr22_learning_path_draft.py` (Postgres thật).

- RED: 1 error lúc nạp, `ModuleNotFoundError: No module named 'haido_api.draft_path'`. Trước khi viết code, hai test cuối đổi từ "biến môi trường `draft`" sang app riêng `haido_api.demo`.
- GREEN: 11 passed; `uv run pytest -q` → 1856 passed, không test nào bị bỏ qua; `check_gates.py` → 10 pass, 0 fail.
- RED lần hai, sau khi xem ảnh: Frontend `not_ready` vẫn mang lưu ý bản nháp → 1 failed, 10 passed. GREEN: 11 passed.
- Image thật (compose.local + compose.demo), snapshot 2026-11-25: Backend 14 kỹ năng ở ô `vn.backend.entry` (78 tin); Data Engineer quay về `vn.data_engineer` (168 tin); Frontend chưa có lộ trình.

## Đợt 4 (2026-11-25): làm lại theo chủ đề, kiểu roadmap.sh

Lý do: người dùng thấy màn chưa giống roadmap.sh; chọn phương án đổi cấu trúc (chủ đề, chọn một) và giữ nền tối.

- RED API: 14 failed, 85 passed, 2 errors (chi tiết ở `specs/212-hinh-lo-trinh-hoc/tdd.md`, đợt B). RED cổng FR-24: 6 failed, 56 passed (khóa `topics` lạ, file nháp chưa được quét).
- RED web: `npx vitest run tests/fr22-lo-trinh-hoc.test.tsx` → 13 failed (chưa có tên chủ đề, "Chọn một", màu và chú giải, "Lựa chọn thay thế"; envelope sai `title`/`choose_one` vẫn đọc được).
- Test cũ đổi theo hợp đồng mới: chặng 1 là Git và Linux; câu đi hết lộ trình; bỏ hai test chia trái phải theo nhóm, thay bằng test so le theo chặng.
- GREEN: `npx vitest run` → 34 files, 441 passed. Sau khi xem ảnh, tên song ngữ dài làm vỡ ô ở 1024px: thêm test tên ngắn (RED: 1 failed) rồi sửa → 442 passed; `npx tsc --noEmit`, `npm run lint` thoát 0.
- `uv run pytest -q` (Postgres thật) → 1879 passed; `check_gates.py` → 10 pass, 0 skip, 0 fail.
- Mọi kỹ năng core/common của hai ô demo có trên nháp (so với DB `haido_demo`); 75 link tài liệu đã gọi thử: hai link không trả 200 (`dev.mysql.com`, `learnenglish.britishcouncil.org`) đã thay bằng link trả 200.
- Image thật, Chrome headless: 360 (backend, data_engineer, ngăn mở), 1024, 1280px: không cuộn ngang, không ô bấm dưới 44px, không chữ bị cắt, 360px không đường nối.

## Sau khi mở PR (2026-11-25)

CI đỏ ở `ruff check .` (4 lỗi I001, chưa chạy lệnh này trước khi đẩy) và GitGuardian (mật khẩu mặc định của Postgres local lặp lại trong `compose.demo.yml`). Sửa import; `compose.demo.yml` đọc mật khẩu từ `HAIDO_LOCAL_DB_PASSWORD`, không có mặc định. Không đổi hành vi.

## Đợt #216 (2026-11-25): lộ trình thật trong StatMarket

Lý do: phần ghép và nội dung chuyển chỗ; màn và app demo không đổi.

RED và GREEN: `specs/216-lo-trinh-that/tdd.md`.

## Đợt 5 (2026-11-27, Hướng B): mở khóa chọn cấp bậc & lộ trình từ CV

Chi tiết RED/GREEN cho chọn `level` và tải CV trên `/co-van`: [specs/cv-advisor-roadmap/tdd.md](../cv-advisor-roadmap/tdd.md).

## Đợt sửa 2026-11-27 (#230, hình tin dán "Soi tin")

**Vì sao sửa**: #230 thêm nguồn `posting_check` vào `SOURCE_ENV`, bảng `[posting_match]` vào `config/rules.toml`, ô `vn.backend.junior` vào
`fake_market.json`, route `posting-reads` và `posting-check`. Các file của issue này bị chạm: `deploy/compose.demo.yml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `tests/api/test_fr22_learning_path_draft.py`.

**Hành vi của issue này**: không đổi; không AC nào của #217 đúng khác đi. Mọi thay đổi chỉ cộng thêm (khóa nguồn mới, mục cấu hình mới, ô và hàng
fixture mới, hàng tài liệu mới, nguồn `posting_check` trong các lời gọi `create_app` của test).

**RED/GREEN**: RED (chạy thật): trả 13 file test cũ dựng create_app với năm nguồn về bản ở HEAD rồi chạy với code mới thì 109 failed, 54 lỗi, 32 passed (thiếu nguồn posting_check). GREEN: sau khi thêm nguồn và sửa các file, uv run pytest -q toàn bộ được 2029 passed (không còn test nào đỏ của issue này). Chi tiết ở specs/230-hinh-soi-tin/tdd.md.

## Đợt sửa 2026-12-01 (#213, thứ tự lộ trình qua phép 8)

**Vì sao sửa**: #213 bỏ `order_key` và cho `build_stages`, validator `LearningPathData` và `advisor_service` gọi phép 8 `order_path`. Hành vi của issue này không đổi (thứ tự trong chặng vẫn theo FR-22, không AC nào đúng khác đi, hình response giữ nguyên). RED/GREEN: không có test cũ nào đỏ; test mới ở `specs/213-thu-tu-lo-trinh/tdd.md`.

## Đợt #122, #123 (2026-12-02)

Lý do: sửa `web/app/components/advisor/learning-path-screen.tsx`: đọc lộ trình đã tải trước khi đổi vai trò (#222); tick trên link chia sẻ khi chưa trả lời chỉ đổi bản trên màn (#123); truyền lộ trình cho form CV (#201). Màn lộ trình, chặng, ngăn chi tiết và các AC của #217 không đổi; `web/lib/learning-path.ts` không đổi.

RED và GREEN: `specs/122-so-sanh-hai-huong/tdd.md`, `specs/123-chia-se-lo-trinh/tdd.md`. `npx vitest run tests/fr22-lo-trinh-hoc.test.tsx` vẫn pass trong lượt chạy toàn bộ (472 passed).

## Đợt sửa nút sao chép (2026-12-02)

Lý do: sửa `learning-path-screen.tsx` (nút "Sao chép link lộ trình" báo đã chép sai). Màn lộ trình và AC của #217 không đổi.

RED và GREEN: `specs/123-chia-se-lo-trinh/tdd.md`.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.demo.yml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `tests/api/test_fr22_learning_path_draft.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt #371 (2026-12-05)

Lý do: DEC-14 (người dùng quyết định 2026-12-05) bỏ bước giảng viên rà soát. Xóa `draft_path.py`; `haido_api.demo` dùng `load_sources()`. Test `test_gh216_app_demo_dung_ban_nhap_cho_lo_trinh` đổi tên thành `test_gh371_app_demo_dung_stat_market_cho_lo_trinh`; màn không đổi.

RED: 29 failed, 240 passed. GREEN: 269 passed trong cùng lệnh; xem `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/language-shares`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/fake_market.py` (thêm `language_shares` cho bản giả). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Lệnh: `uv run pytest -q tests/api/test_gh121_tai_lieu_lo_trinh.py tests/api/test_gh371_noi_dung_lo_trinh.py tests/api/test_fr22_learning_path.py tests/api/test_fr22_learning_path_graph.py tests/api/test_fr23_blurbs.py tests/api/test_gh213_order_path.py tests/api/test_gh371_lo_trinh_demo.py tests/tools/test_fr24_loi_dan_khong_so.py` (Postgres thử trên cổng 5433) và `npx vitest run tests/gh121-tai-lieu-lo-trinh.test.tsx tests/fr22-lo-trinh-hoc.test.tsx tests/fr22-learning-path-fixture.test.ts tests/advisor-cv-roadmap.test.tsx` trong `web/`.

Hành vi (test nằm trong tên): nạp `resources` và mọi luật kiểm; `resource_domains` và khớp tên miền phụ, không khớp đuôi chuỗi; schema `PathResource.kind/cost`, `PathSkill.resources`, `LearningPathData.not_on_path`; thứ tự và ô ẩn của `not_on_path` ở `ready()`, bản giả và so với `skill-rates`; web gom nhóm, nhãn, câu, kiểm hợp đồng.

RED (chạy thật 2026-12-07, test mới và test cũ đã sửa sang hình mới, trên code chưa sửa): Python 103 failed, 222 passed trong 8 file (gồm 35 trong file mới: các ca "từ chối" đỏ vì mã cũ cũng ném `ValueError` nên một số xanh sớm; ca nhận hợp lệ, schema, `not_on_path`, bản giả đều đỏ). Web 46 failed, 47 passed trong 4 file (đỏ vì fixture mới có `resources` mà web cũ đòi `resource`, và chưa có nhóm, nhãn, câu).

GREEN (đo ngày 2026-12-07, sửa lại cho đúng): cùng lệnh, file mới `test_gh121_tai_lieu_lo_trinh.py` 85 passed; web `npx vitest run` 700 passed (55 file). File nội dung `haido_api/content/learning_path.json` ĐÃ được viết lại trong thay đổi này (bản ghi trước đó nói là chưa viết lại là sai): thêm `resource_domains`, `resources` trên mọi nút và 42 nút mới (34 của backend, 8 của data_engineer) chọn từ tỷ lệ kỹ năng theo cấp của snapshot prod 2026-12-07. Cả bộ chạy trên đúng file thật, không còn bản chuyển tạm: `uv run pytest -q tests/api` 1403 passed, `uv run pytest -q --ignore=tests/api` 1596 passed, web `npx vitest run` 700 passed (số đo trước các sửa review ghi ở `specs/371-noi-dung-lo-trinh/tdd.md`, đợt 2026-12-07 sửa review). Nói rõ về các ca "từ chối": các ca `load_paths` từ chối và `PathSkill` từ chối đã xanh trước khi đổi code, vì mã cũ từ chối hình mới bằng lý do khác (khóa lạ `resources`, thiếu `resource`), nên chúng chưa chứng minh luật mới; chỉ các ca nhận hợp lệ, schema nhận, `not_on_path` và bản giả đỏ vì đúng hành vi mới.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).


## Đợt 2026-12-08 (#117, web)

Lý do sửa: #117 sửa file web mà issue này từng đụng: `web/lib/skill-profile-view.ts` (thêm trường `pairsHref` vào `SkillProfileLine` (dựng bằng `skillPairsHref(role, skill)`); `pathHref`, `learningPathHref` không đổi); `web/tests/fr22-mo-lo-trinh-tu-ky-nang.test.tsx` (thu hẹp bốn truy vấn liên kết (dòng 49, 53, 64, 66) về liên kết lộ trình: `getByRole("link", { name: /Spring Boot/ })` thành `{ name: /lộ trình/ }`, `queryByRole("link")` (dòng đã tick, Java và Spring Boot sau khi tick) thành `queryByRole("link", { name: /lộ trình/ })`, `getByRole("link")` (sau khi bỏ tick) thành `getByRole("link", { name: /lộ trình/ })`. Lý do: mỗi dòng giờ có thêm liên kết "Hay đi cùng" nên truy vấn "mọi liên kết" khớp nhiều hơn một. Điều các test chứng minh không yếu đi: dòng chưa tick có liên kết lộ trình tới `/co-van?role=backend&level=entry&skill=spring_boot`, dòng đã tick không có liên kết lộ trình, tick thì mất, bỏ tick thì trở lại). Hành vi và AC của issue này không đổi. RED: bản test cũ (lấy từ `origin/main`) của hai file `fr22-mo-lo-trinh-tu-ky-nang.test.tsx` và `fr18-fr19-us-a2-ac.test.tsx` chạy trên code web mới: 3 test đỏ ("Found multiple elements with the role link" ở cả hai file; "expected <a> to be null" ở dòng đã tick của fr22), đo ngày 2026-12-08. GREEN: bản đã thu hẹp xanh; `cd web && npx vitest run` toàn bộ xanh (số liệu cuối ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.
- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#139 AC2)

Lý do: cổng FR-22 mở rộng sang tín hiệu và câu nhận định, `deferred.json` bỏ mục `FR-22`. Không đổi hành vi hay AC của issue này, nên không có RED mới. RED/GREEN: `specs/139-cong-tat-dinh-lo-trinh/tdd.md`, đợt 2026-12-08; `check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
