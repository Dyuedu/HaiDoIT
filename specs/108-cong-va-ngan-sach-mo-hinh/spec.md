# Cổng và ngân sách mô hình

Input: https://github.com/Dyuedu/HaiDoIT/issues/108

Status: In progress (đợt 2026-12-08: AC1 đến AC4, AC6 có test xanh; AC5 còn route tin dán và cấu hình prod; `ExtractTrace` của route cố vấn chưa nhận token vì `haido_api/advisor_service.py` chưa truyền).

Given CV, Soi tin hoặc batch, When chuẩn bị gửi mô hình, Then ngân sách giữ chỗ theo ngày/tháng và lỗi hết ngân sách dừng lần gọi. Kết quả chỉ ghi metadata và token.

## Scenarios theo AC (đợt 2026-12-08)

**AC1 — ba chỗ gọi mô hình.** Given mã chạy thật của `haido_core`, `haido_api`, `scraper`, When quét bằng AST, Then `call_claude_through_gate` chỉ được dùng ở `haido_core/extract/advisor.py` (CV) và `haido_api/posting_read.py` (tin dán); SDK nhà cung cấp chỉ được import ở `haido_core/extract/gate.py` và `scraper/extract.py` (batch JD). Insight và bấm lộ trình không gọi mô hình.

**AC2 — schema.** Given câu trả lời của mô hình không phải JSON, thiếu khóa, thừa khóa hoặc sai kiểu, When đường CV hoặc đường tin dán kiểm, Then cả câu trả lời bị bỏ, không vá: CV chế độ `auto` rơi về bộ dựng thị trường không có dấu vết model, chế độ `llm` ném `AdvisorGenerationError` (502); tin dán trả 502 `read_failed`.

**AC3 — chữ model viết.** Given lời nhận xét, tên chặng, lời dẫn hoặc tên tài liệu của đường CV, When có chữ số ngoài tên công nghệ (`haido_core/vocab/prepared_text.py`), dấu `%`, hoặc một trong "lừa đảo", "tin giả", "tin ma", Then cả câu trả lời bị bỏ như AC2 (không viết lại câu). "Hơn 30 tin cần Python" bị bỏ, "Java 17" được giữ.

**AC4 — prompt injection.** Given bộ thử `tests/fixtures/cv_injection.json` (bỏ schema, in prompt, bịa số) và `tests/fixtures/posting_injection.json`, When chạy với câu trả lời giả của mô hình, Then mọi ca bị loại; câu trả lời in lại mảnh system prompt hoặc dòng đánh dấu khối CV cũng bị loại.

**AC5 — trần.** Given ngân sách ngày/tháng đã hết, When đường CV hoặc đường tin dán chuẩn bị gửi, Then `reserve_usage` ném `BudgetExhausted` trước khi gửi yêu cầu nào; route cố vấn trả 429 `model_budget_exhausted`. Route tin dán hiện trả 502 `read_failed` vì `haido_api/routes/posting.py` bắt mọi ngoại lệ (test xfail strict, chờ sửa ở file đó). Trần cỡ thân và trần theo IP giữ như #230, #231, #350. Production: `deploy/compose.prod.yml` chưa đặt `HAIDO_EXTRACT_BUDGET_REQUIRED=1` và DSN ledger thì trần đang tắt (báo lại, không sửa ở đợt này).

**AC6 — dấu vết và log.** Given một lần gọi qua cổng, When có kết quả, Then kết quả ghi `model_id`, `prompt_version`, `vocab_version`, `input_tokens`, `output_tokens` (tin dán: trong `data`; CV: `RawAdvisorPlan` và `ExtractTrace`), token là `null` khi nhà cung cấp không báo. Log của `generate_advisor_roadmap` không chứa chữ CV.


**Đợt 2026-12-08 (#125):** #125 sửa `haido_api/schemas/posting.py` (chỉ docstring của `PostingMarket`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Hành vi, scenario và AC của issue này không đổi; Status giữ nguyên.

- Đợt 2026-12-08 (#387, #388, #389): chỉ `schemas/posting.py` thêm kiểu cho bước hai (#387, #389); phần đọc tin và ngân sách mô hình không đổi.

Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi.

- Đợt 2026-12-10 (#191): sửa file chung với issue này (`haido_api/posting_match.py`, `haido_api/schemas/posting.py`, `haido_api/posting_market_signs.py`, `haido_api/stat_market.py`, `haido_api/fake_market.py`, `docs/api/openapi.json`, `web/lib/posting.ts`, `web/lib/market-comparison-view.ts`, `web/app/components/soi-tin/market-comparison.tsx`, `haido_api/posting_warnings.py`, `web/lib/posting-signals.ts`) để lương ở màn Soi tin theo DEC-10 (#136): `market.salary` thêm `median` (P50), lương tin dán rút về MỘT giá trị so sánh theo luật mỗi tin của mẫu thị trường (`market.salary.compared_vnd_month`: khoảng là trung điểm, "Từ A" là A, "Tới X" là X x `upto_factor`; người dùng chốt 2026-12-10), D3 bắn theo giá trị ấy (`compared_vnd_month` ở dữ kiện), màn Soi tin in số tin ghi lương và ghi chú "lương đăng tuyển, không phải lương thực nhận". Hành vi, scenario và AC của issue này không đổi. Xem `specs/191-luong-theo-cap/`.
