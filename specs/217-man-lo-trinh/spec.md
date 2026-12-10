# Feature Specification: Màn lộ trình học theo chặng

**Feature Branch**: `gh-217-man-lo-trinh`

**Created**: 2026-11-25

**Status**: Đợt 2026-12-07 (#121, DEC-14 sửa): tài liệu thành `resources` (2 đến 5, có `kind` và `cost`, cho phép trả phí có nhãn) và thêm `not_on_path`; xem phần "Đợt 2026-12-07 (#121, DEC-14 sửa)" ở cuối file. Ngăn chi tiết không còn "một tài liệu miễn phí" mà là các tài liệu gom theo loại với nhãn Miễn phí hay Trả phí; màn thêm một câu khi API ghi `not_on_path`. (Cũ:) Implemented, chờ merge. 2026-12-05 (#371, DEC-14 (người dùng quyết định 2026-12-05, #371)): `haido_api/draft_path.py` đã xóa, `haido_api.demo` dùng `load_sources()` như prod, không còn lưu ý `draft_path`; FR-006 (demo) và FR-007 đọc theo đó. 2026-11-25: thêm app demo chạy bằng snapshot thật (`haido_api.demo`, một phần của #216; #216 chưa xong). 2026-11-25 đợt 4: người dùng thấy màn chưa giống roadmap.sh, chọn làm lại theo chủ đề, giữ nền tối. Đợt 2026-12-07 (#115, review fixes): #115 sửa 3 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 3 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117, web): #117 sửa 2 file web mà issue này từng đụng (chỉ thêm, và thu hẹp truy vấn liên kết ở test cũ; chi tiết ở plan.md và tdd.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 3 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#217](https://github.com/Dyuedu/HaiDoIT/issues/217) — Show the learning path as stages. Phục vụ story #121 (US-C1). Đọc hình response của #212 (dữ liệu giả; bản thật ở #216). Người dùng chọn giao diện kiểu roadmap.sh (25/11/2026): lấy cách trình bày, không lấy nội dung.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Xem lộ trình theo chặng và đánh dấu kỹ năng đã có (Priority: P1)

Một sinh viên mở `/co-van?role=backend`. Trục giữa là các chủ đề theo thứ tự học, mỗi chủ đề có một cụm ô kỹ năng ở một bên, so le phải trái, nối bằng đường chấm. Họ đánh dấu kỹ năng đã có và thấy chặng sau lên thay.

**Why this priority**: AC 1 của #217; AC 1, 2, 3 của #121.

**Independent Test**: `web/tests/fr22-lo-trinh-hoc.test.tsx`.

**Acceptance Scenarios**:

1. **Given** lộ trình `ready`, **When** mở màn, **Then** mỗi chặng của API là một mục có số chặng và tên chủ đề; kỹ năng trong chặng đúng thứ tự API (cốt lõi trước), mỗi ô có tên ngắn và tỷ lệ; nhóm hiện bằng màu có chú giải và bằng chữ cho trình đọc màn hình; "Kỹ năng nền tảng (cần cho X)" (FR-20) ở ngăn chi tiết và cho trình đọc màn hình.
1a. **Given** chặng `choose_one`, **When** xem, **Then** cụm nằm trong khung "Chọn một"; có một kỹ năng là chặng "Đã xong"; ngăn chi tiết liệt kê "Lựa chọn thay thế".
2. **Given** một kỹ năng chưa có, **When** đánh dấu "Đã có", **Then** nút hiện "Đã có" ngay, hồ sơ trình duyệt được lưu, API được hỏi lại với `have=`, dòng "N/M" lấy từ API. Bỏ đánh dấu thì trở lại. (AC 1)
3. **Given** kỹ năng cuối còn thiếu của chặng đang học, **When** đánh dấu, **Then** chặng đó ghi "Đã xong", chặng sau thành "Đang học" (`aria-current="step"`) và kỹ năng còn thiếu của nó lên khung "Học tiếp" ở đầu màn. (AC 1)
4. **Given** mọi chặng đã xong (`current_stage = null`), **When** xem, **Then** màn nói "Bạn đã đi hết các chặng của lộ trình này.", không chặng nào đang học; "N/M" vẫn đếm kỹ năng.
5. **Given** API trả `have_on_path` và `current_stage`, **When** vẽ, **Then** màn dùng nguyên hai số đó, không tự đếm (AD-22).
6. **Given** URL có `level=senior`, **When** mở, **Then** lộ trình vẫn hỏi `level=entry` (#134); lối về hồ sơ kỹ năng giữ cấp của URL.

### User Story 2 - Trên điện thoại là danh sách (Priority: P1)

**Why this priority**: AC 2 của #217; AC 6 của #121.

**Independent Test**: `web/tests/fr22-lo-trinh-hoc.test.tsx`; Chrome headless 360px.

**Acceptance Scenarios**:

1. **Given** màn hẹp hơn `lg` (1024px), **When** xem, **Then** không đường nối nào hiện, mọi chặng và kỹ năng xếp một cột theo thứ tự API, không cuộn ngang. (AC 2)
2. **Given** trình đọc màn hình, **When** đọc, **Then** đường nối bị ẩn (`aria-hidden`); mỗi kỹ năng chỉ có một nút và một ô tick trong DOM.

### User Story 3 - Mở một kỹ năng để xem chi tiết (Priority: P2)

Kiểu roadmap.sh: bấm một nút mở ngăn chi tiết. Phần màn của AC 1 #218; nội dung (lời dẫn, tài liệu đã rà soát) vẫn là việc của #218.

**Independent Test**: `web/tests/fr22-lo-trinh-hoc.test.tsx`.

**Acceptance Scenarios**:

1. **Given** một nút, **When** bấm, **Then** ngăn mở với tỷ lệ, nhóm, lời dẫn, "Cần học trước", "Học xong thì học được", các tài liệu gom theo loại kèm nhãn Miễn phí hay Trả phí (đợt 2026-12-07), ô "Tôi đã có kỹ năng này". Không gọi thêm API (FR-23).
2. **Given** ngăn đang mở, **When** bấm Escape hay Đóng, **Then** ngăn đóng, focus về nút đã mở.
3. **Given** `?skill=spring_boot`, **When** mở trang, **Then** ngăn của Spring Boot mở sẵn (#153). Kỹ năng không có trên lộ trình thì nói "… không nằm trên lộ trình của vai trò này."; mã lạ không được in.

### Edge Cases

- `not_ready`: "Lộ trình học có thứ tự cho vai trò này đang được biên soạn." và lối sang hồ sơ kỹ năng (AC 2 của #121).
- 404 `unknown_cell` (chưa có snapshot; prod trước #216): câu của API, không "Thử lại", vẫn có lối sang hồ sơ kỹ năng. Mạng hỏng: có "Thử lại".
- Mọi tỷ lệ `null_data`: mỗi nút ghi "chưa đủ dữ liệu", không %, không nhóm, không câu "Tính trên … tin".
- Cụm một kỹ năng: một cột hẹp; cụm lẻ: ô cuối chiếm cả hàng.
- Không có `role`: dùng vai trò mục tiêu đã lưu (FR-14); chưa có thì mời chọn, không gọi API lộ trình.
- Đang tải lại sau khi đánh dấu: giữ số cũ, thứ tự không nhảy.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Thứ tự, chặng, chặng đang học, "N/M" và tỷ lệ lấy nguyên từ `learning-path` (AD-7, AD-22).
- **FR-002**: Hồ sơ đọc và ghi qua `profile-store.ts` (AD-23); đánh dấu giữ nguyên vai trò và cấp đã lưu.
- **FR-003**: Câu trên màn không chứa số; số ở ô riêng (DEC-6). Số chặng là thứ tự, không phải số thống kê.
- **FR-004**: `fetchLearningPath` từ chối envelope sai hợp đồng, link tài liệu không phải https, hoặc của vai trò hay cấp khác.
- **FR-007**: Nội dung nháp (`haido_api/content/learning_path.json` (chuyển chỗ ở #216)) do nhóm tự soạn, không chép từ roadmap.sh; phủ mọi kỹ năng core và common của Backend (entry) và Data Engineer (mọi cấp) ở snapshot 2026-11-25; snapshot sau có thể thêm kỹ năng chưa có trong nháp.
- **FR-005**: Nút, liên kết và ô tick cao tối thiểu 44px.

- **FR-006** (demo) [bị thay thế bởi DEC-14 (#371): không còn đồ thị chưa rà soát, không còn lưu ý "bản nháp", demo dùng `StatMarket` như prod]: `haido_api.demo:app` đọc mọi phép từ snapshot thật; lộ trình lấy tỷ lệ, nhóm và ô của `skill-rates` thật, ghép với đồ thị chưa rà soát, kèm lưu ý "bản nháp". Chỉ `deploy/compose.demo.yml` chạy app này; `main:app`, prod và compose.local không đổi (#96, #309).

## Success Criteria *(mandatory)*

- **SC-001**: `cd web && npx vitest run` xanh; `npx tsc --noEmit`, `npm run lint`, `npm run build` xong.
- **SC-002**: Chrome headless 360px: không cuộn ngang, không đường nối; 1024px và 1280px: có đường nối.

## Assumptions

- #121 AC 1 và AC 5 (số thật, thứ tự từ đồ thị đã rà soát) là việc của #213–#216, không phải của màn này.
- "in stages, core before common" của #121: mỗi chủ đề là một chặng, cốt lõi đứng trước trong từng chặng (người dùng chọn 2026-11-25).
- Kỹ năng đã có vẫn nằm trên lộ trình và được tô (FR-010 của #212).


## Thay đổi sau merge (2026-11-27, Hướng B — CV Advisor)

Người dùng chọn **Hướng B**: mở khóa chọn `Cấp bậc` (`level`) trên `/co-van` và tích hợp tải CV + đối chiếu JD + LLM:
- `web/app/co-van/page.tsx` đọc `initialLevel` từ URL (`entry` chỉ là mặc định `DEFAULT_PATH_LEVEL` trong `web/lib/learning-path-view.ts`, bỏ khóa cứng `level = entry` của #134).
- `web/app/components/advisor/learning-path-screen.tsx` thêm `<FilterSelect label="Cấp bậc" />` và nhúng `CvAdvisorForm` (`web/app/components/advisor/cv-advisor-form.tsx`) gọi `POST /api/v1/advisor/roadmap`.
- Đánh dấu `have` trên `PathGraph` khi đang xem lộ trình sinh từ CV cập nhật trực tiếp trạng thái lộ trình & hồ sơ trình duyệt mà không phải upload lại CV. Chi tiết: [specs/cv-advisor-roadmap/spec.md](../cv-advisor-roadmap/spec.md).

## Đợt #371 (2026-12-05): demo dùng nguồn thật

Theo DEC-14 (người dùng quyết định 2026-12-05, #371): app demo không còn lộ trình "bản nháp". `haido_api.demo:app = create_app(load_sources())`; lộ trình ở demo giống prod. Màn không đổi.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

Ngăn chi tiết không còn "một tài liệu miễn phí" mà là các tài liệu gom theo loại với nhãn Miễn phí hay Trả phí; màn thêm một câu khi API ghi `not_on_path`.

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
- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/fake_market.py` (chỉ `posting_check` và hàm mới `_posting_sample`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
