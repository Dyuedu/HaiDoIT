# Feature Specification: API trả lộ trình đã xếp kèm tỷ lệ của từng kỹ năng

**Feature Branch**: `gh-216-lo-trinh-that`

**Created**: 2026-11-25

**Status**: Đợt 2026-12-07 (#121, DEC-14 sửa): tài liệu thành `resources` (2 đến 5, có `kind` và `cost`, cho phép trả phí có nhãn) và thêm `not_on_path`; xem phần "Đợt 2026-12-07 (#121, DEC-14 sửa)" ở cuối file. Response ghép tỷ lệ thật nay thêm `not_on_path` và đổi `resource` thành `resources`; tỷ lệ, ô và quay về không đổi. (Cũ:) Một phần. Từ 2026-12-05 (#371, DEC-14 (người dùng quyết định 2026-12-05, #371)) bỏ cổng giảng viên rà soát: vai trò có trong `learning_path.json` là `ready`, nội dung tự kiểm lúc nạp; các scenario về `review` và `draft_path` ở dưới không còn đúng. (Cũ:) AC 2 xong. AC 1: phần API xong và có test với lộ trình được đánh dấu đã rà soát, nhưng chưa vai trò nào có biên bản rà soát (#96) và thứ tự của #213 chưa có. Không đóng issue. Đợt 2026-12-07 (#115, review fixes): #115 sửa 3 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 5 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#216](https://github.com/Dyuedu/HaiDoIT/issues/216) — Return an ordered path with each skill's share. Phục vụ story #121.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Vai trò chưa có lộ trình đã rà soát nói rõ là chưa sẵn sàng (Priority: P1)

**Independent Test**: `tests/api/test_fr22_learning_path_stat.py`.

**Acceptance Scenarios**:

1. **Given** nguồn `stat` và vai trò có `review = null` hoặc không có nội dung, **When** gọi ở bất kỳ cấp hợp lệ nào, **Then** 200 `not_ready`, không chặng, `entry_cell_id` có trong `meta.cells`, `have_ignored` xếp A–Z; màn dẫn sang hồ sơ kỹ năng (#217). (AC 2)
2. **Given** vai trò không có trong `config/rules.toml`, **Then** 404 kèm ngày snapshot; chưa có snapshot đọc được thì 404 không ngày.

### User Story 2 - Lộ trình đã rà soát có tỷ lệ thật (Priority: P1)

**Independent Test**: `tests/api/test_fr22_learning_path_stat.py`.

**Acceptance Scenarios**:

1. **Given** vai trò có `review`, **When** gọi, **Then** `ready`; ô, tỷ lệ, nhóm và ngày snapshot bằng `skill-rates` cùng vai trò, cấp; trong mỗi chặng cốt lõi đứng trước thường gặp; không có lưu ý bản nháp. (AC 1)
2. **Given** cùng yêu cầu, **Then** chỉ đọc `stat_*` và `snapshots`, không tổng hợp lại (AD-7).

### User Story 3 - Dấu rà soát không thể có do nhầm (Priority: P1)

1. **Given** `review` thiếu, sai hình, ngày sai hay biên bản rỗng, **When** nạp nội dung, **Then** lỗi nêu vai trò; không bao giờ thành "đã rà soát".
2. **Given** một vai trò có `review`, **When** chạy test, **Then** file biên bản phải có trong `docs/`.
3. **Given** app demo, **When** hiện lộ trình chưa rà soát, **Then** luôn kèm lưu ý `draft_path`; lớp đó không có trong `IMPLEMENTATIONS`.

### Edge Cases

- Vai trò chưa rà soát và không có tin nào ở snapshot: vẫn `not_ready`, ô entry `n = 0`.
- Đã rà soát nhưng không nút nào có số ở ô: 404 kèm ngày.
- Không tập nào đủ mẫu: mọi tỷ lệ `null_data` (#212).
- Giới hạn đã biết (#371): khi ô đủ số nhưng một tổ tiên kéo vào qua `requires` không có hàng `stat_skill_rates` ở ô đó, cả lộ trình trả 404 `unknown_cell` (`ready()` trả `None`). Chưa xảy ra: probe trên dữ liệu prod 2026-12-05 cho thấy mọi cấp của backend và data_engineer đều `ready`. Không đổi hành vi.

## Requirements *(mandatory)*

- **FR-001** [bị thay thế bởi DEC-14 (#371): vai trò có trong `learning_path.json` là `ready`, không còn `review`]: `StatMarket.learning_path` chỉ hiện lộ trình có `review`.
- **FR-002**: Tỷ lệ lấy từ chính `StatMarket.skill_rates`, không có đường tính riêng (ràng buộc từ #151).
- **FR-003**: Nội dung ở `haido_api/content/learning_path.json`, cổng FR-24 quét.

## Ngoài phạm vi

- Biên bản rà soát (#96), thứ tự bằng phép 8 (#213), bật Backend và Data Engineer (#214, #215). `order_path` trả một dãy còn hợp đồng hiện tại xếp theo chủ đề: cách ghép là việc của #213.
- Phát hiện nội dung bị sửa sau khi rà soát: `_note` yêu cầu rà soát lại, chưa có kiểm tự động.

## Success Criteria *(mandatory)*

- **SC-001**: `uv run pytest -q` xanh với Postgres thật; 10 cổng xanh.
- **SC-002** [bị thay thế bởi DEC-14 (#371): `main:app` trả `ready` cho vai trò có nội dung, không còn app demo riêng với lưu ý]: Trên snapshot thật, `main:app` trả `not_ready` cho Backend; app demo trả lộ trình kèm lưu ý.

## Đợt #371 (2026-12-05): bỏ cổng rà soát

Theo DEC-14 (người dùng quyết định 2026-12-05, #371): bỏ `review`, `Review`, `DRAFT_NOTE`, `draft_path.py` (`DraftPathMarket`). Vai trò có trong file nội dung là `ready`; vai trò không có vẫn `not_ready` (AC 2 đúng). AC 1 vẫn đúng và không còn điều kiện biên bản. Nội dung tự kiểm lúc nạp (khóa vai trò đúng `skills`, `topics`; mã trong từ vựng; lời dẫn không rỗng; tài liệu có `title` và `url` https; kỹ năng của chủ đề có nút). Chi tiết: `specs/371-noi-dung-lo-trinh/`.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Response ghép tỷ lệ thật nay thêm `not_on_path` và đổi `resource` thành `resources`; tỷ lệ, ô và quay về không đổi.

Scenario của đợt này (mỗi AC của thay đổi có một scenario; test nằm ở `tests/api/test_gh121_tai_lieu_lo_trinh.py` và `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`):

1. **Given** file nội dung có kỹ năng với `resources` gồm 2 đến 5 tài liệu `{title, url, kind, cost}` đúng luật, **When** `load_paths`, **Then** nạp được và giữ nguyên thứ tự; **Given** khóa cũ `resource`, hoặc `resources` ngoài 2 đến 5 mục, tiêu đề rỗng, URL không `https://` có tên miền, `kind` hay `cost` ngoài tập, khóa thừa hay thiếu, URL trùng trong cùng kỹ năng, **Then** `ValueError` nêu vai trò và mã kỹ năng, không nạp nửa vời.
2. **Given** một kỹ năng, **When** nạp, **Then** có ít nhất một tài liệu `learn` miễn phí, tối đa một `overview`, xếp theo loại (`overview`, `learn`, `practice`) và trong cùng loại miễn phí trước trả phí; ngược lại là `ValueError`.
3. **Given** `resource_domains` (list không rỗng các tên miền viết thường, không trùng) ở cấp trên của file, **When** nạp, **Then** tên miền của URL phải bằng một mục hoặc là tên miền phụ của nó (`docs.python.org` khớp `python.org`, `evilpython.org` thì không); thiếu hay sai `resource_domains`, hay khóa lạ ở cấp trên (ngoài `_note`, `resource_domains`, `roles`), là `ValueError`.
4. **Given** `GET /api/v1/learning-path` ở vai trò có lộ trình, **When** đọc `data.stages[].skills[]`, **Then** mỗi kỹ năng có `resources` (2 đến 5, đúng luật trên, schema kiểm lại) thay cho `resource`; `PathResource` có `kind` và `cost`.
5. **Given** ô đã dùng (sau khi quay về) có kỹ năng `core` hoặc `common` mà vai trò không có nút, **When** gọi, **Then** `data.not_on_path` là mã các kỹ năng đó, core trước common, tỷ lệ giảm dần, mã A-Z; rỗng khi nhóm bị ẩn hay `not_ready`; không trùng và không có trên lộ trình (schema kiểm).
6. **Given** màn lộ trình, **When** mở ngăn một kỹ năng, **Then** tài liệu gom dưới "Tìm hiểu" (overview), "Học" (learn), "Thực hành" (practice), bỏ nhóm rỗng, giữ thứ tự API; mỗi link có nhãn chữ "Miễn phí" hoặc "Trả phí" và mở tab mới với `rel="noopener noreferrer"`.
7. **Given** `not_on_path` không rỗng, **When** mở màn lộ trình, **Then** có một câu "Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: A, B." (tên theo từ vựng, không chữ số, không đếm); rỗng thì không có câu.
8. **Given** envelope có `resources` sai hợp đồng hay thiếu `not_on_path`, **When** web đọc, **Then** coi là không đọc được (như mọi lỗi hợp đồng khác).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
