# Feature Specification: Bỏ bước giảng viên rà soát nội dung lộ trình

**Feature Branch**: `gh-371-bo-ra-soat-lo-trinh`

**Created**: 2026-12-05

**Status**: Đợt 2026-12-07 (#121, DEC-14 sửa): tài liệu thành `resources` (2 đến 5, có `kind` và `cost`, cho phép trả phí có nhãn) và thêm `not_on_path`; xem phần "Đợt 2026-12-07 (#121, DEC-14 sửa)" ở cuối file. AC của issue này về "một link miễn phí cho mỗi kỹ năng, không có khóa học trả phí" được người dùng sửa ngày 2026-12-07: nay là 2 đến 5 tài liệu có phân loại, trả phí được phép khi có nhãn và luôn có ít nhất một `learn` miễn phí. (Cũ:) Đã làm xong, chờ merge. Đã sửa theo review 2026-12-05 (kiểm lúc nạp đầy đủ, từ vựng thật, URL, test không ghim danh sách vai trò). Đợt 2026-12-07 (#115, review fixes): #115 sửa 6 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 7 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 7 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/envelope-meta.md`, `docs/api/openapi.json`, `haido_api/fake_market.py`, `haido_api/stat_market.py`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

**Input**: GitHub issue [#371](https://github.com/Dyuedu/HaiDoIT/issues/371) — DEC-14: learning-path content no longer needs a lecturer review. Quyết định của người dùng ngày 2026-12-05. #96 đóng vì đã bị thay thế.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Các issue bị ảnh hưởng đã được viết lại (Priority: P1)

Các issue từng ghi "giảng viên rà soát" là điều kiện (#121, #213, #214, #215, #216, #96) đã được sửa lời trên GitHub theo DEC-14.

**Acceptance Scenarios**:

1. **Given** các issue trên, **When** đọc thân issue, **Then** không còn điều kiện giảng viên rà soát; #96 đã đóng vì bị thay thế. Việc này đã làm xong trên GitHub trước khi bắt đầu code, nên không có test; spec của #212, #213, #216, #217 được cập nhật cùng commit này. (AC 1)

### User Story 2 - API không đọc `review`, nội dung tự kiểm lúc nạp (Priority: P1)

**Acceptance Scenarios**:

1. **Given** vai trò có trong `haido_api/content/learning_path.json`, **When** gọi `/api/v1/learning-path`, **Then** `ready` ở các cấp `entry`, `junior`, `all` (đã kiểm cho từng vai trò có nội dung) khi ô có số; không có lưu ý `draft_path`. Vai trò không có trong file vẫn `not_ready`. (AC 2)
2. **Given** một vai trò còn khóa `review` hoặc bất kỳ khóa lạ nào ngoài `skills` và `topics`, **When** nạp file, **Then** `ValueError` nêu vai trò.
3. **Given** mã kỹ năng ngoài từ vựng (đúng định dạng mà không có trong từ vựng cũng bị từ chối), lời dẫn rỗng, tài liệu thiếu `title`, `url` không phải https hay không có tên miền, hoặc kỹ năng của chủ đề không có nút, **When** nạp file, **Then** `ValueError` nêu vai trò và mã kỹ năng.
4. **Given** app demo, **When** dựng, **Then** dùng `load_sources()` như prod; không còn `DraftPathMarket`.
5. **Given** file nội dung thật, **When** nạp, **Then** giữ hai vai trò C1 `backend` và `data_engineer`, mọi vai trò nằm trong `config/rules.toml`; thêm vai trò vào file không cần sửa test.

6. **Given** file sai hình dạng (không phải object, `roles` không phải object, node hay chủ đề thiếu hoặc sai kiểu khóa, trùng mã kỹ năng, kỹ năng ở hai chủ đề, `requires` trỏ mã không có nút), **When** nạp file, **Then** luôn là `ValueError` nêu vai trò (và mã kỹ năng khi có), không bao giờ `KeyError` hay `TypeError`, vì `advisor_service` chỉ bắt `(OSError, ValueError)`.

### Edge Cases

- Giới hạn đã biết: khi ô đủ số nhưng một tổ tiên kéo vào qua `requires` không có hàng `stat_skill_rates` ở ô đó, cả lộ trình trả 404 `unknown_cell`. Probe trên dữ liệu prod 2026-12-05: mọi cấp của backend và data_engineer đều `ready`, nên chưa xảy ra. Không đổi hành vi (xem cả spec #216).
- Đồ thị trái chủ đề vẫn là `PathGraphError` như cũ.
- Vai trò trong file nhưng không có tin nào ở snapshot: vẫn 200 `ready` hay 404 theo logic cũ của `ready()` (không đổi).

## Requirements *(mandatory)*

- **FR-001**: `load_paths` đòi mỗi vai trò có đúng khóa `{skills, topics}` và chạy các kiểm tra nội dung ở trên.
- **FR-002**: `StatMarket._path_for` trả `self._paths.get(role)`; bỏ `Review`, `DRAFT_NOTE`, `RolePath.review`, `draft_path.py`.
- **FR-003**: Cổng FR-24 (`tools/gates/check_gates.py`) chấp nhận khóa vai trò `{skills, topics}`.

## Success Criteria

- `uv run pytest -q`, `ruff check .` và `tools/gates/check_gates.py` xanh (số liệu thật ở `tdd.md`).
- Test `ready` chạy cho từng vai trò có nội dung ở ba cấp `entry`, `junior`, `all` (`StatMarket`, Postgres thật) và `meta` của lộ trình `ready` được kiểm ở `test_ad17_meta_nguon_stat.py`.

## Ngoài phạm vi

- Thêm vai trò mới (#372, #373); đổi kỹ năng, lời dẫn hay tài liệu hiện có.

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do sửa: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121.

AC của issue này về "một link miễn phí cho mỗi kỹ năng, không có khóa học trả phí" được người dùng sửa ngày 2026-12-07: nay là 2 đến 5 tài liệu có phân loại, trả phí được phép khi có nhãn và luôn có ít nhất một `learn` miễn phí.

Scenario của đợt này (mỗi AC của thay đổi có một scenario; test nằm ở `tests/api/test_gh121_tai_lieu_lo_trinh.py` và `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`):

1. **Given** file nội dung có kỹ năng với `resources` gồm 2 đến 5 tài liệu `{title, url, kind, cost}` đúng luật, **When** `load_paths`, **Then** nạp được và giữ nguyên thứ tự; **Given** khóa cũ `resource`, hoặc `resources` ngoài 2 đến 5 mục, tiêu đề rỗng, URL không `https://` có tên miền, `kind` hay `cost` ngoài tập, khóa thừa hay thiếu, URL trùng trong cùng kỹ năng, **Then** `ValueError` nêu vai trò và mã kỹ năng, không nạp nửa vời.
2. **Given** một kỹ năng, **When** nạp, **Then** có ít nhất một tài liệu `learn` miễn phí, tối đa một `overview`, xếp theo loại (`overview`, `learn`, `practice`) và trong cùng loại miễn phí trước trả phí; ngược lại là `ValueError`.
3. **Given** `resource_domains` (list không rỗng các tên miền viết thường, không trùng) ở cấp trên của file, **When** nạp, **Then** tên miền của URL phải bằng một mục hoặc là tên miền phụ của nó (`docs.python.org` khớp `python.org`, `evilpython.org` thì không); thiếu hay sai `resource_domains`, hay khóa lạ ở cấp trên (ngoài `_note`, `resource_domains`, `roles`), là `ValueError`.
4. **Given** `GET /api/v1/learning-path` ở vai trò có lộ trình, **When** đọc `data.stages[].skills[]`, **Then** mỗi kỹ năng có `resources` (2 đến 5, đúng luật trên, schema kiểm lại) thay cho `resource`; `PathResource` có `kind` và `cost`.
5. **Given** ô đã dùng (sau khi quay về) có kỹ năng `core` hoặc `common` mà vai trò không có nút, **When** gọi, **Then** `data.not_on_path` là mã các kỹ năng đó, core trước common, tỷ lệ giảm dần, mã A-Z; rỗng khi nhóm bị ẩn hay `not_ready`; không trùng và không có trên lộ trình (schema kiểm).
6. **Given** màn lộ trình, **When** mở ngăn một kỹ năng, **Then** tài liệu gom dưới "Tìm hiểu" (overview), "Học" (learn), "Thực hành" (practice), bỏ nhóm rỗng, giữ thứ tự API; mỗi link có nhãn chữ "Miễn phí" hoặc "Trả phí" và mở tab mới với `rel="noopener noreferrer"`.
7. **Given** `not_on_path` không rỗng, **When** mở màn lộ trình, **Then** có một câu "Các kỹ năng phổ biến ở cấp này chưa có trong lộ trình: A, B." (tên theo từ vựng, không chữ số, không đếm); rỗng thì không có câu.
8. **Given** envelope có `resources` sai hợp đồng hay thiếu `not_on_path`, **When** web đọc, **Then** coi là không đọc được (như mọi lỗi hợp đồng khác).

## Đợt 2026-12-07 (sửa theo review của #121)

Lý do: review của thay đổi #121 yêu cầu một luật URL dùng chung, `resource_domains` chặt hơn, luồng CV theo cùng luật, `not_on_path` có nghĩa rõ, một chủ đề nội dung sai, và vài chỗ web.

**AC trên GitHub được sửa theo quyết định của người dùng ngày 2026-12-07** (phiên chính cập nhật GitHub; đợt này không sửa GitHub): #121 AC4 "một tài liệu miễn phí" nay là 2 đến 5 tài liệu có phân loại; các hàng bảng và AC2 của #371 nói "một link miễn phí cho mỗi kỹ năng, không có khóa học trả phí" nay cho phép trả phí có nhãn, luôn có ít nhất một `learn` miễn phí; tiêu đề #218 theo đó. Không AC nào khác của issue này đổi.

Scenario của đợt này (test nằm ở `tests/api/test_gh121_tai_lieu_lo_trinh.py`, `tests/core/test_gh121_advisor_resources.py`, `tests/api/test_advisor_roadmap.py`, `web/tests/gh121-tai-lieu-lo-trinh.test.tsx`):

9. **Given** một URL tài liệu, **When** nạp nội dung, kiểm schema `PathResource` hay dựng lộ trình từ CV, **Then** cùng một luật (`haido_core/domain/resource_url.py`): chỉ `https://`, không có dấu gạch ngược, `@`, khoảng trắng hay cổng; fragment được phép; hai URL của cùng một kỹ năng trùng nhau khi tên miền viết thường, đường dẫn bỏ `/` cuối, bỏ fragment, giữ query. Loader và luồng CV còn đòi tên miền thuộc `resource_domains`; schema chỉ kiểm cú pháp vì không thấy danh sách.
10. **Given** `resource_domains`, **When** nạp, **Then** mục là hậu tố dùng chung (`github.io`, `gitlab.io`, `herokuapp.com`, `js.org`, `netlify.app`, `vercel.app`, `pages.dev`, `blogspot.com`, `web.app`, `firebaseapp.com`) hay đuôi cấp hai của quốc gia (đúng hai nhãn, nhãn đầu thuộc `co, com, or, go, ac, gov, edu, net, org`, nhãn sau hai chữ cái, như `or.jp`, `co.uk`, `com.vn`) là `ValueError`. File nội dung ghi tên miền cụ thể (`google.github.io`, `learngitbranching.js.org`, `the-internet.herokuapp.com`, `www.irodori.jpf.go.jp`, `www.nhk.or.jp`) và không có mục nào mà không URL nào dùng.
11. **Given** lộ trình dựng từ CV, **When** nút có `resources` đã biên soạn đúng luật, **Then** dùng nguyên; sai bất kỳ chỗ nào thì dùng bản dự phòng, không bao giờ 500; nút của chính vai trò đang hỏi thắng nút của vai trò khác. Không có nội dung: bài tổng quan `overview` (tìm Wikipedia theo tên) cộng một `learn` miễn phí là URL của mô hình khi nó qua luật chung và thuộc `resource_domains`, không thì liên kết roadmap.sh; loại URL trùng theo khóa chuẩn hóa; luôn từ 2 mục; tiêu đề của mô hình cắt ở 120 ký tự.
12. **Given** `not_on_path`, **When** tính, **Then** là kỹ năng `core` hoặc `common` của ô mà nội dung của vai trò không có nút, trừ kỹ năng người dùng đã có (`have` ở luồng thống kê; CV cộng `have` ở luồng CV) và trừ kỹ năng đã nằm trên lộ trình (hợp đồng schema). Luồng CV tính theo nội dung biên soạn, không theo kế hoạch đã tỉa của mô hình. Web ghi nguyên văn câu cũ, không chữ số.
13. **Given** nội dung `backend`, **When** đọc chủ đề "Framework phía máy chủ" (`choose_one`), **Then** không còn `hibernate` và `entity_framework` (ORM, không thay nhau với framework); hai kỹ năng nằm ở chủ đề không `choose_one` "ORM và truy cập dữ liệu" ngay sau đó.
14. **Given** envelope, **When** web kiểm, **Then** từ chối URL có `\` hay `@`, `resources` sai thứ tự loại, và `not_ready` có `not_on_path` không rỗng; liên kết tài liệu có `break-words min-w-0`; `key` React là khóa chuẩn hóa; có fixture từ API giả với `not_on_path` không rỗng được dựng thành câu trên màn.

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

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-08 (#125 nguồn `stat`, migration 0018 `stat_posting_distributions`): `haido_api/stat_market.py` (`StatMarket.posting_check` đọc `stat_posting_distributions` cho mục `market` và D1, D3); `haido_api/fake_market.py` (`build_warnings` của bản giả nhận `market=market_sign_inputs(...)` (D1, D3 đánh giá được)). Hành vi và AC của issue này không đổi. Xem `specs/125-so-sanh-thi-truong/`.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
