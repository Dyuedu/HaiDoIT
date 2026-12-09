# RED và GREEN

## RED

- `pytest tests/api/test_advisor_learning_path_coverage.py`: một ca đỏ vì nội dung chỉ có Backend và Data Engineer.
- `npm test -- tests/advisor-study-guide.test.tsx`: một suite đỏ vì chưa có thành phần kế hoạch thực hành.

## GREEN

- Chạy các bộ test `test_fr22_learning_path*`, `test_advisor_learning_path_coverage.py` và `test_advisor_roadmap.py` trên PostgreSQL thử nghiệm: 177 test qua.
- Chạy Vitest cho kế hoạch thực hành, sơ đồ lộ trình, luồng đọc CV và chia sẻ: 80 test qua. ESLint cho các file web đã sửa, TypeScript và build Next.js đều qua.
- Cổng kiến trúc của CI: 10 cổng qua.
- Mở 70 URL khác nhau của tài liệu theo chặng và tài liệu kỹ năng dùng cho vai trò mới: tất cả trả HTTP 200. Tỷ lệ kỹ năng entry trên API công khai có giao với danh mục biên soạn ở cả 16 vai trò cụ thể.
- Chờ nhóm rà soát nội dung trong PR và xác nhận endpoint trên production sau khi phát hành.

## Hồi quy khi mở rộng độ phủ

- RED: CI Python ở a780c75 báo 18 ca đỏ. Fixture tạo trùng ô AI/ML và Frontend, dùng Frontend làm ví dụ thiếu lộ trình, hoặc đòi mọi vai trò có chặng chọn một.
- GREEN: 82 test qua trên PostgreSQL, gồm ba suite bị ảnh hưởng và kiểm tra độ phủ. Dùng Vai trò khác để kiểm tra trạng thái thiếu lộ trình. Chặng chọn một vẫn phải có ít nhất hai lựa chọn và hành vi chọn một của Backend vẫn được kiểm.

## Đợt 2026-12-07: gộp với #380 (mười bốn vai trò mới) sang dạng `resources[]`

- Lý do: #380 thêm 14 vai trò (138 nút) vào `learning_path.json` theo dạng cũ `resource: {title,url}`, trong khi thay đổi này đổi nội dung sang `resources[]` (hai đến năm tài liệu, phân loại overview, learn, practice, free, paid) kèm `resource_domains` và `not_on_path`.
- Cách làm: giữ nguyên chủ đề, `requires`, `foundation` và lời dẫn của 14 vai trò; đổi từng nút sang `resources`. 43 mã kỹ năng dùng lại danh sách đã kiểm của Backend hoặc Data Engineer; 54 mã có liên kết mới (giữ liên kết của #380 làm tài liệu học miễn phí khi còn mở được và đúng chủ đề, thêm một bài Wikipedia làm tổng quan, một số có thêm bài thực hành). Thêm 26 tên miền mới vào `resource_domains` (tên miền chia sẻ như `jakevdp.github.io` và `www.gov.uk` ghi đúng tên miền).
- Test của #380 còn kỳ vọng dạng cũ (`tests/api/test_advisor_learning_path_coverage.py`) đã sửa sang `resources`.
- Mở thử mọi URL mới: Wikipedia qua API MediaWiki, còn lại GET một lần cộng tối đa một lần thử lại; các liên kết trả 404, 403 hoặc lỗi chứng chỉ được thay trước khi ghi vào file.
- GREEN: `pytest tests/api` toàn bộ qua (gồm `test_fr23_blurbs.py` và cổng FR-24); `tests/steps tests/db`: 270 qua; phần còn lại của `tests/`: 1346 qua; Vitest 713 qua; `tsc --noEmit`, ESLint, `ruff check` sạch; `check_gates.py` 10 cổng qua.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/skill-pairs` và loại `pair_share`); `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/fake_market.py` (thêm `skill_pairs` của bản giả)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/envelope-meta.md` (thêm mục `GET /api/v1/level-ladder`); `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/fake_market.py` (thêm `level_ladder` của bản giả). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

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

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
