# Feature Specification: Cố vấn lộ trình roadmap.sh từ CV, Level, Vị trí & dữ liệu JD (Hướng B)

**Feature Branch**: `gh-216-lo-trinh-that`  
**Created**: 2026-11-27  
**Status**: In Progress (theo yêu cầu người dùng chọn Hướng B ngày 27/11/2026). 2026-12-02: model và prompt chuyển vào `config/extract.toml`, kết quả thêm `extract`, trần lượt theo IP (#350); NFR-15 đã đổi để cho phép Hướng B, model `claude-haiku-5-5` (`docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`, chốt 2026-12-02). Văn bản CV gửi model đã xóa định danh (#355).   Đợt 2026-12-07 (#115, review fixes): #115 sửa 2 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi.
**Input**: Người dùng upload CV (PDF/DOCX), chọn cấp bậc (`level`) và vị trí việc làm mong muốn (`role`), hệ thống (LLM kết hợp dữ liệu yêu cầu kỹ năng từ các JD của nhà tuyển dụng trong lĩnh vực & cấp bậc đó) vạch ra lộ trình học hiển thị theo giao diện `roadmap.sh` (`/co-van`).

> [!IMPORTANT]
> **Thay đổi có chủ đích so với AC/quyết định cũ (đã báo và được người dùng xác nhận chọn Hướng B):**
> - **#134 (`DEC-8`) & #217 AC6**: `/co-van` không còn khóa cứng `level = entry`; người dùng chọn được cấp bậc mong muốn (`entry`, `intern`, `fresher`, `junior`, `mid`, `senior`, `lead`, `all`).
> - **#108 (`Q.1`), #121, #138 (`FR-24`), #139 (`FR-22`)**: Cho phép LLM (khi có API key) tổng hợp cấu trúc chặng, lời giải thích cá nhân hóa (`advisor_summary`, `blurb`) dựa trên CV + thống kê kỹ năng JD thật từ `stat_skill_rates` cho mọi vai trò/cấp bậc, thay vì chỉ giới hạn ở đồ thị soạn sẵn cho `backend`/`data_engineer`. Toàn bộ số liệu thống kê (`rate`, `group`, `n`) vẫn do server gắn từ `MarketReadModel` (`AD-7`, `AD-17`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Upload CV, chọn vị trí và level để nhận lộ trình roadmap.sh (Priority: P1)

Người dùng mở `/co-van`, chọn **Vị trí việc làm mong muốn** (`role`) và **Cấp bậc** (`level`), tích đồng ý điều kiện xử lý CV, tải lên file CV (PDF hoặc DOCX, tối đa 5 MB). Hệ thống đọc CV trong bộ nhớ, đối chiếu với yêu cầu kỹ năng từ các JD tuyển dụng của `(role, level)` đó, gọi LLM (hoặc bộ phân tích dự phòng khi offline/không có key) để tổng hợp lộ trình từng chặng kiểu `roadmap.sh`, tô sẵn các kỹ năng người dùng đã có từ CV và giải thích các khoảng trống cần học.

**Why this priority**: Đây là luồng lõi mà người dùng yêu cầu trực tiếp.

**Independent Test**: `tests/api/test_advisor_roadmap.py` & `web/tests/advisor-cv-roadmap.test.tsx`.

**Acceptance Scenarios**:

1. **Given** một file CV PDF/DOCX hợp lệ (≥ 30 ký tự có nghĩa), đã tích đồng ý, đã chọn `role` và `level`, **When** gửi yêu cầu tạo lộ trình (`POST /api/v1/advisor/roadmap`), **Then** server đọc file hoàn toàn trong bộ nhớ (không file tạm, không lưu văn bản CV vào DB/log), lấy yêu cầu kỹ năng JD của `(role, level)` từ `MarketReadModel.skill_rates`, sinh lộ trình `stages` hợp lệ theo `LearningPathData` (`Envelope`), gắn `rate` & `group` từ số liệu JD thật, đánh dấu `have = true` cho các kỹ năng có trong CV, và trả về `200` kèm `cv_skills`, `missing_core_skills`, `advisor_summary`, `generation_mode`, `path` và `meta`.
2. **Given** phản hồi `200` từ API, **When** hiển thị trên `/co-van`, **Then** hồ sơ trình duyệt (`haido:profile`) tự cập nhật `role`, `level`, `skills` (`cv_skills` gộp hợp lệ), tóm tắt phân tích CV và sơ đồ `PathGraph` kiểu `roadmap.sh` hiển thị đầy đủ các chặng, trạng thái `Đã xong` / `Đang học`, và bấm vào từng node mở `SkillPanel`.
3. **Given** người dùng chưa tích ô đồng ý hoặc chưa chọn file/vị trí, **When** bấm *"Tạo lộ trình từ CV"*, **Then** hệ thống chặn gửi request lên server và hiển thị thông báo nhắc nhở rõ ràng (`role="alert"`).
4. **Given** lộ trình dựng từ CV (đợt 2026-12-07, #121), **When** dựng `resources` của từng nút, **Then** nút có `resources` đã biên soạn đúng luật chung (`haido_core/domain/resource_url.py`: https, không `\`, `@`, khoảng trắng, cổng; không trùng sau chuẩn hóa; tên miền thuộc `resource_domains`) thì dùng nguyên, sai bất kỳ chỗ nào thì dùng bản dự phòng chứ không trả 500; nút của vai trò đang hỏi thắng nút của vai trò khác; nút không có nội dung thì có bài `overview` (Wikipedia tìm theo tên kỹ năng) cộng một `learn` miễn phí là URL do mô hình đề xuất khi nó qua luật chung và thuộc `resource_domains`, không thì liên kết `https://roadmap.sh/search?q=<tên>`; URL trùng theo khóa chuẩn hóa bị loại; luôn có từ 2 mục; tiêu đề do mô hình đưa cắt ở 120 ký tự.
5. **Given** cùng lộ trình, **When** tính `path.not_on_path`, **Then** là kỹ năng `core` hoặc `common` của ô mà nội dung biên soạn của vai trò không có nút, trừ kỹ năng người dùng đã có (CV cộng `have`) và kỹ năng đã nằm trên lộ trình; không tính theo kế hoạch đã tỉa của mô hình.

### User Story 2 - Chọn level và tương tác trực tiếp trên sơ đồ roadmap.sh (Priority: P1)

Người dùng có thể đổi **Cấp bậc** (`level`) ngay trên `/co-van` (mặc định vẫn là `entry` nếu URL không chỉ định), có thể giữ nguyên hoặc tick/bỏ tick kỹ năng ngay trên từng node của sơ đồ `PathGraph` để cập nhật tiến độ `N/M` và chặng đang học ngay lập tức.

**Why this priority**: Yêu cầu người dùng chỉ định rõ phải chọn được `level` và xem/tương tác kiểu `roadmap.sh`.

**Independent Test**: `web/tests/fr22-lo-trinh-hoc.test.tsx` & `web/tests/advisor-cv-roadmap.test.tsx`.

**Acceptance Scenarios**:

1. **Given** người dùng mở `/co-van?role=backend&level=senior`, **When** trang tải hoặc khi đổi ô Cấp bậc từ `entry` sang `mid`/`senior`, **Then** hệ thống giữ và dùng đúng `level` đã chọn (cả khi gọi `GET /api/v1/learning-path` lẫn khi gửi CV lên `POST /api/v1/advisor/roadmap`).
2. **Given** lộ trình đã tạo từ CV hiển thị trên `PathGraph`, **When** người dùng tick/bỏ tick một kỹ năng trên node, **Then** trạng thái `have`, `have_on_path`, `current_stage` và hồ sơ trình duyệt cập nhật nhất quán mà không bắt upload lại CV.

### User Story 3 - Xử lý lỗi CV scan, file quá cỡ, sai định dạng & chế độ không có LLM key (Priority: P2)

**Acceptance Scenarios**:

1. **Given** file CV > 5 MB hoặc sai định dạng (không phải PDF/DOCX hoặc magic byte sai), **When** tải lên, **Then** bị từ chối ở lớp streaming trước khi đọc hết body (`413` / `415`) và thông báo tiếng Việt.
2. **Given** file PDF/DOCX ảnh scan hoặc rỗng (`< 30` ký tự chữ đọc được), **When** phân tích, **Then** trả `422` `cv_unreadable` ngay mà không gọi LLM, kèm gợi ý xuất PDF có lớp chữ (Word/Canva/Overleaf), dùng DOCX hoặc tự chọn kỹ năng.
3. **Given** môi trường chưa cấu hình LLM API key (`ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GEMINI_API_KEY`) hoặc cấu hình `HAIDO_ADVISOR_MODE=offline`, **When** gọi tạo lộ trình, **Then** hệ thống dùng bộ trích xuất từ vựng song ngữ (`skills_seed.json`) + bộ xếp lộ trình thị trường từ `skill_rates` + `learning_path.json` (nếu có) để vẫn trả về lộ trình `roadmap.sh` hợp lệ với `generation_mode = "market_fallback"`.

## Requirements *(mandatory)*

- **FR-001**: Endpoint `POST /api/v1/advisor/roadmap` nhận `multipart/form-data` (`cv`, `role`, `level`, `consent`) qua `haido_api/uploads.py` (không dùng `UploadFile`, `File(`, `Form(`, `request.form()`, `tempfile`).
- **FR-002**: Parser CV trong `haido_core/extract/cv_parser.py` xử lý PDF (`pypdf` trên `BytesIO`) và DOCX (`zipfile` + `xml.etree.ElementTree` trên `BytesIO`) hoàn toàn trong RAM; không ghi file tạm, không lưu/log nội dung CV (`AD-11`).
- **FR-003**: Generator `haido_core/extract/advisor.py` hỗ trợ gọi LLM qua `httpx` (Anthropic, OpenAI-compatible, Gemini) với prompt bảo vệ trước prompt injection, ràng buộc danh sách mã kỹ năng hợp lệ (`skills_seed.json`) và dữ liệu yêu cầu JD thật của `(role, level)`.
- **FR-004**: Server hậu kiểm mọi output từ LLM: sửa mọi cạnh vòng/ngược chặng thành DAG tăng chặng hợp lệ; ép `rate` và `group` lấy 100% từ `MarketReadModel.skill_rates(role, level)`; bỏ URL không qua luật chung hoặc ngoài `resource_domains` (thay bằng bản dự phòng ở Acceptance Scenario 4) hoặc cụm từ cấm (`FR-25/31/47`).
- **FR-005**: Next.js proxy `web/app/api/[...path]/route.ts` hỗ trợ `POST` chuyển tiếp `multipart/form-data` an toàn lên FastAPI (giữ nguyên rule chống path traversal).
- **FR-006**: Giao diện `/co-van` (`LearningPathScreen`) cho phép chọn `Vai trò`, `Cấp bậc` (`level`), upload CV + checkbox đồng ý, hiển thị tiến trình từng bước, tóm tắt đối chiếu CV–JD và sơ đồ `PathGraph` kiểu `roadmap.sh`.

## Success Criteria

- **SC-001**: Toàn bộ Python unit tests (`pytest -q -m "not postgres"`), `ruff check .`, và 10 cổng kiến trúc `tools/gates/check_gates.py --require AD-1 AD-17 AD-25 AD-2 AD-7 FR-25/31/47 AD-11 FR-22 FR-24` PASS.
- **SC-002**: Toàn bộ Web Vitest (`npm run test`), `npx tsc --noEmit`, `npm run lint`, và `npm run build` PASS.
- **SC-003**: `docs/api/openapi.json` khớp 100% với `app.openapi()` (`test_ad17_routes.py`).

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_core/extract/cv_parser.py`: PDF chỉ đọc tối đa 10 trang đầu (`MAX_PDF_PAGES`) để CV scan dài bị báo trong một giây.
- `web/app/components/advisor/cv-advisor-form.tsx`: khi lỗi là `cv_unreadable`, dưới thông báo có lời mời chọn tệp khác và link tới `/ho-so-ky-nang?role=&level=`.
- `web/tests/advisor-cv-roadmap.test.tsx`: thêm test cho lời mời khi CV scan (#196) và dòng tiến trình theo từng khung stream (#203).
- `tests/core/test_cv_parser.py`: thêm test PDF 50 trang trong một giây và trần số trang (#196).

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`. Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#139 AC2)

Sửa file chung với issue này (`tools/gates/check_gates.py`, `tools/gates/deferred.json`, test của cổng): cổng FR-22 thêm probe tín hiệu và câu nhận định, mục `FR-22` rời sổ hoãn (sổ nay `{}`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `haido_core/domain/REGISTRY.md` (thêm một câu: phép 5 có thân hàm ở `percentiles.py`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `docs/api/openapi.json`, `docs/api/envelope-meta.md` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
