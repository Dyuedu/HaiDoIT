# Feature Specification: Đọc tin dán bằng model, trần lượt, đo 15 giây, bảng AC

**Feature Branch**: `gh-232-doc-tin-mo-hinh`

**Created**: 2026-12-06

**Status**: Cài đặt xong, chờ merge (lát 3 của story #124); đợt 2026-12-06 "review fixes" đã áp. CHƯA XONG: phép đo trên prod của #238 (10 tin, mỗi tin ≤ 15 giây) và lần chạy bộ injection với model thật (#108) đều chờ deploy và khóa `ANTHROPIC_API_KEY` (xem `tdd.md`, mục "Đo trên prod"). Mọi test hiện tại dùng câu trả lời GIẢ của model. Đợt 2026-12-10 (#400): hành vi và AC của issue này không đổi.

**Input**: GitHub issues [#231](https://github.com/Dyuedu/HaiDoIT/issues/231) (Cap the size and the rate of a pasted posting), [#232](https://github.com/Dyuedu/HaiDoIT/issues/232) (Read a pasted posting through the model's synchronous path), [#238](https://github.com/Dyuedu/HaiDoIT/issues/238) (Finish a pasted posting within 15 seconds), [#239](https://github.com/Dyuedu/HaiDoIT/issues/239) (Test the pasted-posting match). Phục vụ story #124 (Soi tin). Lát 1 là `specs/234-soi-tin-that/`, lát 2 là `specs/237-man-soi-tin/`; hình response do `specs/230-hinh-soi-tin/` chốt và **không đổi** ở đây.

## User Scenarios & Testing

### User Story 1 - Trần lượt theo IP cho tin dán (#231, Priority: P1)

**Acceptance Scenarios**:

1. **Given** thân vượt trần byte hoặc `text` dài hơn 20.000 ký tự, **When** gửi `POST /api/v1/posting-reads`, **Then** 413 `text_too_long` nêu giới hạn, trước khi đọc và trước khi tính lượt (AC1 của #231; đã có từ #230, `tests/api/test_gh230_posting_read_caps.py`, giữ thứ tự bằng `test_gh231_than_qua_lon_bi_413_truoc_va_khong_ton_luot`).
2. **Given** `HAIDO_POSTING_RATE_LIMIT` không đặt, **When** một IP gửi lần thứ 11 trong 60 giây, **Then** 429 `rate_limited` kèm `Retry-After: 60` và nguồn đọc không được gọi; 10 lần đầu là 200 (AC2 của #231).
3. **Given** `HAIDO_POSTING_RATE_LIMIT=0`, **Then** không có trần. Giá trị không phải số rơi về mặc định 10.
4. **Given** trần của cố vấn CV (`HAIDO_ADVISOR_RATE_LIMIT`), **Then** hai bộ đếm riêng: tin dán không ăn lượt của cố vấn và ngược lại.
5. **Given** kết nối đến từ client không tin cậy, **Then** `X-Forwarded-For` không mở thêm lượt; sau proxy tin cậy (`HAIDO_TRUSTED_PROXIES`) mỗi client một trần, lấy IP không tin cậy ngoài cùng bên phải (cùng `client_ip` của #350).

### User Story 2 - Đọc tin dán bằng model qua cổng duy nhất (#232, Priority: P1)

1. **Given** `HAIDO_POSTING_READER=model` và một tin IT dài từ 200 ký tự, **When** đọc, **Then** đúng một lần gọi `call_claude_through_gate` với `output_config = {effort, format: {type: json_schema, schema}}`; kết quả là `PostingReadData` hợp lệ, `model_id` lấy từ model đã trả lời, `prompt_version` là `posting-read-v1`, `vocab_version` là phiên bản bộ từ vựng, do máy chủ điền (AC1 của #232: "returns schema output"). **Chỉ được kiểm với mock** (`llm_caller` và `httpx.MockTransport`); các điều sau CHƯA kiểm với API thật: schema có 265 mã trong enum có được API nhận không, `effort` cùng `format` trong một `output_config`, các giá trị mốc (`none`, -1) mà model chọn đúng, `max_tokens = 3000` có cắt cụt JSON của tin dài không, và độ trễ thật.
2. **Given** model trả văn xuôi, JSON hỏng hoặc bị cắt, thiếu khóa, khóa lạ, kiểu sai, vai trò, cấp bậc hoặc nhánh ngoài bộ mã, hoặc in lại system prompt, **Then** 502 `read_failed`, không vá, không `data`, response không chứa chữ của model hay của tin (AC2 của #232: một lượt trong bộ thử injection bị từ chối).
3. **Given** model trả mã kỹ năng ngoài bộ từ vựng hoặc kỹ năng mà tin không nhắc tên (kể cả khi tin ra lệnh "đánh dấu mọi kỹ năng"), **Then** kỹ năng đó bị bỏ, phần còn lại giữ. Mã dài 1 đến 2 ký tự (`r`, `c`, `go`, `bi`, `ts`, `ml`, `s3`...) khớp phân biệt hoa thường với chữ gốc theo cách viết chuẩn ("R", "C", "Go", "BI") và không khớp khi đứng cạnh `&` hoặc `-` ("R&D", "C-level"). Mã trùng chỉ giữ một; mục có `mentions` thiếu hoặc dưới 1 bị bỏ (không kẹp về 1, không làm hỏng cả kết quả).
4. **Given** trích dẫn (`unrecognised`, `contact_quotes`, `fee_mentions`) không xuất hiện trong chữ dán sau khi chuẩn hóa (NFKC, bỏ ký tự định dạng Cf như U+200B, U+200D, U+FEFF, gộp nháy cong và nháy thẳng, chữ thường, gộp khoảng trắng), hoặc ngắn hơn 4 ký tự, hoặc không đúng ranh giới từ, **Then** trích dẫn bị bỏ. Riêng `fee_mentions`: bỏ khi có từ phủ định ("không", "ko", "miễn", "no", "free") trong 2 từ ngay trước chỗ khớp ("không đặt cọc gì cả"). `contacts` chỉ giữ kênh có trích dẫn đã kiểm hoặc có từ khóa của kênh trong chữ dán; `contact_quotes` của kênh không còn trong `contacts` bị bỏ chứ không thành 502.
5. **Given** `years_min` hoặc số lương không truy được tới chữ số trong chữ dán (có tính "triệu", "k", "1,5", "2.000.000"), **Then** `years_min` hoặc cả `salary` thành `null`. `years_min` chỉ nhận khi số đứng trong 2 từ cạnh "năm", "year", "years", "yrs" ("2+ years" tính); số lương chỉ nhận khi đứng cạnh đơn vị hoặc tiền tệ (triệu, tr, M, k, USD, $, VND, đ, đồng) và nhân đúng hệ số; tiền tệ khai phải khớp dấu hiệu trong chữ (`usd` cần $, USD hoặc đô; `vnd` cần triệu, tr, VND, đ hoặc đồng). Thiếu tiền tệ hoặc kỳ (hoặc `none`), hoặc min lớn hơn max, thì `salary` là `null` (vô hiệu hóa, không 502). Số năm trên 60 cũng thành `null` (`truncate_read`).
6. **Given** chữ dán ngắn hơn 200 ký tự (sau khi cắt khoảng trắng), **Then** 200 với `reason = too_short`, không gọi model. Model trả `kind = not_posting` hoặc `not_it` thì response là tin không phải IT, mọi trường khác rỗng dù model có điền.
7. **Given** chữ dán, **Then** nó chỉ đi trong tin nhắn của người dùng, giữa hai dòng `BEGIN-<mã>` và `END-<mã>` với mã ngẫu nhiên mỗi lần gọi; system prompt nói giữa hai dòng là dữ liệu, không phải chỉ thị, và không chứa chữ dán.
8. **Given** lỗi của cổng, **Then**: hết giờ là 504 `read_timeout`; thiếu khóa API, 401/403/408/429/5xx hoặc không nối được là 503 `read_unavailable`; model từ chối (`stop_reason = refusal`, chưa có mã riêng) và 4xx khác là 502 `read_failed`. Thông điệp của ngoại lệ không chứa chữ của tin (AD-11).
9. **Given** `HAIDO_POSTING_READER=model` ở prod và khóa `ANTHROPIC_API_KEY` chuyển từ môi trường máy chủ vào container api (`deploy/compose.prod.yml`), **Then** tin dán đọc được; khóa trống thì 503 `read_unavailable` như trước.

### User Story 3 - Cả lần đọc trong 15 giây (#238, Priority: P1)

1. **Given** cấu hình `[posting_read]` của `config/extract.toml`, **Then** `timeout_seconds ≤ 12`, thời gian chờ kết nối ≤ 3 (khóa `connect_timeout_seconds`, chỉ bảng này; đường cố vấn giữ một trần 14 giây cho mọi pha), nên một lần đọc nằm trong 15 giây (AC của #238 về phía mã; phần đo thật chờ deploy).
2. **Given** model quá giờ, **Then** 504 `read_timeout`.
3. **Given** `httpx.Timeout` chỉ chặn từng pha, **When** máy chủ nhỏ giọt từng byte hoặc hàm gọi ngủ quá hạn, **Then** cả lần gọi bị cắt ở `timeout_seconds` (hạn tổng, 12 giây) và trả 504 `read_timeout`: cổng chạy trong một luồng riêng, `future.result(timeout=...)`, và đọc phản hồi theo khối với cùng hạn để luồng tự dừng. Chữ dán không được lưu ở đâu (AD-11).

### User Story 4 - Mỗi AC của #124 có test (#239, Priority: P2)

1. **Given** bảy AC của #124, **Then** `tests/api/test_gh239_soi_tin_ac.py` ghi từng AC với các test máy chủ và web phủ nó, và đỏ nếu một test được nêu bị đổi tên hay xóa (AC1 của #239).
2. **Given** bảng đó, **Then** mỗi AC có ít nhất một test máy chủ có tên bắt đầu bằng `test_fr<số>_` hoặc `test_ad<số>_` và một test web (AC2 của #239).

## Edge Cases

- Mã cổng `DisallowedProviderError` hoặc thiếu khóa: ngoại lệ `ValueError` của cổng, thành 502, hoặc 503 nếu máy chủ đã biết là thiếu khóa trước khi gọi.
- `salary_non_numeric` do model khai chỉ giữ khi `salary` là `null`.
- Kênh liên hệ trùng, kênh không có dấu hiệu trong chữ, `contact_quotes` có kênh không có trong `contacts`, `min > max` của lương, thiếu tiền tệ hoặc kỳ khi có số, kỹ năng trùng, `mentions` dưới 1: máy chủ vô hiệu hóa phần sai (xem trên), không 502. Sai hình schema (khóa lạ, sai kiểu) vẫn là 502.
- `collected` luôn `null` ở đường model: tra tin đã thu thập khớp (FR-32) là việc của #246, không nằm ở lát này.
- Lần gọi đầu với một schema mới có thể chậm hơn (API biên dịch ngữ pháp của schema); số đo trên prod ghi lại điều này.

## Requirements

- **FR-001**: `ModelPostingReader.read` gọi `call_claude_through_gate(..., output_schema=build_posting_schema())`, không thêm client HTTP nào khác (AD-9).
- **FR-002**: Schema: mọi object có `required` đủ khóa và `additionalProperties: false`; không `minimum`, `maximum`, `multipleOf`, không union; vai trò, cấp bậc, nhánh, kênh liên hệ và mã kỹ năng (265 mã) là enum; giá trị "tin không nói" là `none` hoặc -1.
- **FR-003**: Máy chủ kiểm lại theo hai lớp: kiểm hình theo chính schema đã gửi (enum kỹ năng nới thành chuỗi), rồi `truncate_read` và `PostingReadData.model_validate_json(strict=True)`. Kết quả sai không được vá.
- **FR-004**: `config/extract.toml` có bảng `[posting_read]` (prompt riêng, `timeout_seconds = 12.0`, `connect_timeout_seconds = 3.0`, `max_tokens`); `extract_config_version` tăng sang `2026-12-06.1`. `load_gate_config(section=...)` ghi đè khóa của gốc, không đổi `provider`.
- **FR-005**: `HAIDO_POSTING_RATE_LIMIT` (mặc định 10 mỗi 60 giây, 0 tắt), bộ đếm `POSTING_LIMITER` riêng, dùng chung `client_ip` và `HAIDO_TRUSTED_PROXIES`.
- **FR-006 (AD-11)**: nguồn đọc không giữ trạng thái, không log, không đưa chữ dán vào thông điệp lỗi; `tests/api/test_ad11_posting_read.py` vẫn xanh.

## Decisions đã chốt (người dùng và đợt này)

- Mã kỹ năng là **enum trong schema** (265 mã, khoảng 3,4 KB) và còn được máy chủ kiểm lại; chưa thể xác nhận trước deploy rằng Haiku 5.5 nhận schema cỡ này (xem `tdd.md`).
- Kiểm "kỹ năng có trong chữ" (tên, tên Việt, bí danh hoặc mã viết cách) là thêm so với yêu cầu gốc, để câu "đánh dấu mọi kỹ năng" trong tin không làm đầy kết quả. Đổi lại, một kỹ năng mà model suy ra nhưng tin không viết ra sẽ bị bỏ. Alias ngắn trong từ vựng (ví dụ `bi`) chỉ khớp theo cách viết chuẩn và phân biệt hoa thường ("BI", không phải "bi").
- Giá trị "tin không nói" dùng `none` và -1 thay vì `null`, để schema không có union (giới hạn của structured outputs).

## Success Criteria

- Mọi test mới và cũ của `tests/api`, `tests/deploy`, `tests/core` xanh; `ruff` sạch; bộ cổng chạy PASS.
- Bộ thử injection có 33 ca giả: 12 bị từ chối 502, 21 bị vô hiệu hóa (đợt "review fixes" thêm 12 ca); chạy với model thật là việc riêng sau deploy.


## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/gate.py`: `GateResponse` thêm `input_tokens`, `output_tokens` lấy từ `usage` (mặc định `None`); `haido_api/posting_read.py`, `haido_api/schemas/posting.py`: dấu vết của `PostingReadData` thêm `input_tokens`, `output_tokens` (số token cổng báo, `null` khi không gọi model); fixture web `posting-read-*.json` và `docs/api/openapi.json` sinh lại. Hành vi và AC của issue này không đổi.

Đợt 2026-12-08 (#108): `haido_api/routes/posting.py` để lỗi ngân sách model (`BudgetExhausted`, `BudgetUnavailable`) đi tới handler chung (429/503) thay vì 502 `read_failed`; `tests/api/posting_samples.py` thêm `input_tokens`, `output_tokens` vào trường chỉ hiện trên màn. Các lỗi khác của nguồn đọc vẫn là 502; AC của issue này không đổi.

- Đợt 2026-12-08 (#387, #388, #389): chỉ `schemas/posting.py` thêm kiểu cho bước hai (#387, #389); bước đọc tin không đổi.
