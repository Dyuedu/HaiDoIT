# Feature Specification: Một cổng extract cho mọi lần gọi mô hình lúc người dùng gửi yêu cầu

**Feature Branch**: `fix/pdf-header-tolerance`
**Created**: 2026-12-02
**Status**: Xong (chờ review). Cập nhật 2026-12-06 (#232): cổng nhận thêm `output_schema` tùy chọn và `load_gate_config(section=)`; cấu hình có bảng `[posting_read]`, `extract_config_version` là `2026-12-06.1`; AC của #350 không đổi. AC4 đạt bằng quyết định đổi NFR-15 chốt 2026-12-02 (`docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`): dùng `claude-haiku-5-5`. Đợt 2026-12-07 (#115, review fixes): #115 sửa 3 file mã mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); test riêng của issue này không đổi; hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#117): #117 sửa 2 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-08 (#118): #118 sửa 2 file mà issue này từng đụng (chỉ thêm, chi tiết ở plan.md); hành vi và AC của issue này không đổi. Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.
**Input**: GitHub issue [#350](https://github.com/Dyuedu/HaiDoIT/issues/350) — Route the CV advisor's model calls through the single extract gate.

## Bối cảnh

Commit `71f506c` (2026-12-02) dựng `haido_core/extract/gate.py` nhưng nghiệm thu cùng ngày thấy:

- Model mặc định `claude-sonnet-4-20250514` gắn cứng trong mã, đã ngừng phục vụ từ 2026-06-15; gate còn gửi `temperature`, mà model hiện hành trả 400. Ở chế độ `auto`, mọi lần gọi lỗi rồi lặng lẽ rơi về `market_fallback`.
- Model và phiên bản prompt đọc từ biến môi trường, không phải config có phiên bản; `model_id`/`prompt_version` không lên kết quả trả về.
- Trần lượt theo IP lấy IP từ `X-Forwarded-For` do client tự gửi: đổi header là có lượt mới. Proxy web (`web/app/api/[...path]/route.ts`) lại không chuyển tiếp header này, nên ở prod mọi người dùng chung một khóa.
- Test "không gọi provider ngoài gate" chỉ tìm tên miền.

Người dùng chọn giữ LLM viết lời dẫn (AC4 nhánh hai): xem `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`.

## User Scenarios & Testing

Đây là task ràng buộc (`type:chore`). "Người dùng" là người gọi API.

### Kịch bản 1 - Một cổng, chỉ Claude, model và prompt từ config có phiên bản (AC1, AC2)

1. **Given** `config/extract.toml` có `extract_config_version`, `model`, `prompt_version`, `effort`, `max_tokens`, **When** đặt `HAIDO_LLM_MODEL`/`HAIDO_ADVISOR_PROMPT_VERSION` khác đi, **Then** `load_gate_config()` vẫn trả giá trị của file.
2. **Given** config thật, **When** đọc, **Then** `provider = anthropic`, model bắt đầu bằng `claude-` và không thuộc danh sách model đã ngừng.
3. **Given** config thiếu `model` hoặc `effort` sai, **When** đọc, **Then** báo `ValueError`.
4. **Given** `provider` là `openai` hoặc `gemini`, **When** gọi gate, **Then** `DisallowedProviderError`, không có request nào đi ra.
5. **Given** gọi thật, **When** gate dựng request, **Then** không có `temperature`/`top_p`/`top_k`, có `output_config.effort` và `max_tokens` của config.
6. **Given** model trả `stop_reason = refusal`, **When** gate đọc, **Then** `GateRefusalError` (advisor rơi về bộ dựng thị trường).
7. **Given** `generation_mode = llm`, **When** API trả kết quả, **Then** `data.extract = {model, prompt_version, config_version}`; không gọi model thì `data.extract = null`.

### Kịch bản 2 - Trần cỡ và trần lượt theo IP (AC3)

1. **Given** `HAIDO_ADVISOR_RATE_LIMIT=2`, **When** cùng một IP gửi lần thứ ba trong 60 giây, **Then** `429 rate_limited`, `Retry-After: 60`.
2. **Given** kết nối không đến từ proxy tin cậy, **When** client đổi `X-Forwarded-For` mỗi lần, **Then** vẫn chung một khóa (lần ba 429).
3. **Given** `HAIDO_TRUSTED_PROXIES` gồm IP của proxy, **When** hai client khác nhau gửi qua proxy, **Then** mỗi client một trần; phần bên trái của header do client tự ghi không đổi được khóa.
4. **Given** 500 IP gửi một lần rồi hết cửa sổ, **When** có lượt mới, **Then** bộ đếm chỉ còn một khóa.
5. **Given** `compose.prod.yml`, **Then** có `HAIDO_TRUSTED_PROXIES`; proxy web chuyển tiếp `x-forwarded-for` ở POST.
6. Trần cỡ: giữ `cv_max_bytes` trong `config/rules.toml` (#140), không đổi.

### Kịch bản 3 - Lời dẫn (AC4)

Model viết `blurb` và `advisor_summary` (giữ Hướng B). Quyết định đổi NFR-15 kèm ước tính chi phí tháng đã chốt ngày 2026-12-02: `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`.

1. **Given** config thật, **Then** `model = claude-haiku-5-5`, đúng model trong quyết định.

### Kịch bản 4 - Test chặn gọi provider ngoài gate (AC5)

1. **Given** một file trong `haido_core/` hoặc `haido_api/` (trừ `gate.py`) import `anthropic`, `openai`, `google.generativeai`, `google.genai`, `mistralai`, `cohere`, hoặc chứa `api.anthropic.com`, `api.openai.com`, `generativelanguage.googleapis.com`, `/v1/messages`, **Then** test đỏ. `scraper/` (trích xuất hằng đêm theo lô) ngoài phạm vi AC này.

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_core/extract/gate.py`: `GateResponse` thêm `input_tokens`, `output_tokens` lấy từ `usage` (mặc định `None`); `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi.

**Đợt 2026-12-08 (#125):** #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
