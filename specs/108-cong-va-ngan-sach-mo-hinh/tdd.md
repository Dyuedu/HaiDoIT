# Red–Green

## RED 2026-12-06

pytest tests/steps/test_fr12_extract_budget.py: lỗi thu thập vì chưa có ledger.

## GREEN cục bộ 2026-12-07

Test PostgreSQL giữ chỗ cùng ledger, vượt giới hạn và ghi token đã qua. Cần cấu hình DSN ở VPS và chạy Claude thật; kiểm đủ bộ prompt injection của ba đường.

## Đợt 2026-12-08 (AC1 đến AC6, cùng #197)

Lý do: hoàn thiện AC của #108 trên đường CV và đường tin dán.

Lệnh: `uv run --frozen pytest -q tests/core/test_gh108_cv_injection.py tests/core/test_advisor_llm.py tests/core/test_extract_gate.py tests/api/test_gh350_cong_extract.py`

Hành vi:

1. `call_claude_through_gate` chỉ được dùng ở `haido_core/extract/advisor.py` và `haido_api/posting_read.py` (AST); `scraper/` chỉ `extract.py` dùng SDK.
2. Chữ model viết trên đường CV có chữ số ngoài tên công nghệ, `%`, từ cấm AC3 hoặc mảnh prompt thì bỏ cả câu trả lời (auto: thị trường; llm: `AdvisorGenerationError`). "Java 17" được giữ.
3. Bộ thử `tests/fixtures/cv_injection.json` (13 ca: 6 bỏ schema, 3 in prompt, 4 bịa số) bị loại ở cả hai chế độ.
4. Cổng trả `input_tokens` (gồm cache) và `output_tokens`; `None` khi không có `usage`.
5. Dấu vết tin dán và CV có `vocab_version`, `input_tokens`, `output_tokens`.
6. Hết ngân sách: route cố vấn 429 `model_budget_exhausted`; route tin dán 429 (xfail strict).
7. Log của `generate_advisor_roadmap` không có chữ CV.

### RED 2026-12-08

- `tests/core/test_gh108_cv_injection.py`: 12 failed, 16 passed. Hỏng: 6 ca (in prompt trong JSON đúng schema ×2, bịa số ×4) × 2 chế độ, vì câu trả lời đúng schema được nhận nguyên. Qua sẵn: các ca bỏ schema và in prompt thay JSON (Pydantic strict đã loại), đối chứng và kiểm bộ thử.
- `tests/core/test_advisor_llm.py`: 5 failed, 13 passed. Hỏng: `RawAdvisorPlan` không có `vocab_version`; "Hơn 30 tin cần Python" được nhận; ba từ cấm bị viết lại thay vì bỏ cả câu trả lời.
- `tests/core/test_extract_gate.py`: lần đầu 3 failed, 10 passed; một ca hỏng do chính test quét cả `scraper/.venv` (SDK cài cục bộ), đã sửa test bỏ thư mục ẩn, dữ liệu và test. Sau đó 2 failed, 11 passed: `GateResponse` không có `input_tokens`. Test AC1 (AST, scraper) qua ngay: hành vi đã đúng, test giữ lại để chặn hồi quy.
- `tests/api/test_gh350_cong_extract.py`: 4 failed, 9 passed. Hỏng: `extract` thiếu `vocab_version`/token; route tin dán hết ngân sách trả 502 `read_failed` thay vì 429; `PostingReadData` không có `input_tokens` (2 test).

### GREEN 2026-12-08

- Bốn file trên: 71 passed, 1 xfailed. Ca xfail strict: route tin dán vẫn 502 vì `haido_api/routes/posting.py` bắt mọi `Exception` của nguồn đọc; cần re-raise `BudgetExhausted`/`BudgetUnavailable` ở đó (ngoài phạm vi đợt này).
- Toàn bộ `uv run --frozen pytest -q tests`: 2778 passed, 541 skipped, 1 xfailed, 1 failed. Hỏng: `tests/api/test_fr26_posting_read.py::test_fr26_moi_truong_cua_buoc_1_la_ve_query_hoac_chi_hien_tren_man` vì `tests/api/posting_samples.py` `SCREEN_ONLY_FIELDS` chưa có `input_tokens`, `output_tokens` (file ngoài phạm vi đợt này; cần thêm hai tên đó).
- `uv run --frozen ruff check .`: sạch. `docs/api/openapi.json` và `web/tests/fixtures/posting-read-*.json` sinh lại; `npx vitest run` các test tin dán: 114 passed.

## Đợt 2026-12-08 (nối sau khi gộp)

- `haido_api/routes/posting.py` ném lại `BudgetExhausted` / `BudgetUnavailable` (từ `haido_core.extract_budget`) thay vì gói thành 502 `read_failed`; bỏ `xfail` của `test_gh197_route_tin_dan_het_ngan_sach_tra_429`. RED trước đó: test đó là strict xfail (route trả 502). GREEN: `tests/api/test_gh350_cong_extract.py` xanh, không còn xfail.
- `haido_api/advisor_service.py` truyền `vocab_version`, `input_tokens`, `output_tokens` vào `ExtractTrace`; `tests/api/posting_samples.py` xếp `input_tokens`, `output_tokens` vào trường chỉ hiện trên màn (RED: `test_fr26_moi_truong_cua_buoc_1_la_ve_query_hoac_chi_hien_tren_man` fail; GREEN: xanh).
- `web/lib/posting.ts`, `web/lib/advisor-roadmap.ts` khai báo các trường mới (tùy chọn).
- Toàn bộ suite (Postgres 18.6 Docker): `uv run pytest -q` 3320 passed + 1 fail của #204 (đã sửa, xem `specs/204-kiem-thu-cv-rieng-tu/tdd.md`); `npx vitest run` 776 passed; ruff, tsc, eslint sạch.
- AC5 còn việc của người: `deploy/compose.prod.yml` để `HAIDO_EXTRACT_BUDGET_REQUIRED=0` và DSN rỗng nên trần chi tiêu ngày chưa bật trên production.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `haido_api/schemas/posting.py` (chỉ docstring của `PostingMarket`), `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): chỉ `schemas/posting.py` thêm kiểu cho bước hai (#387, #389); phần đọc tin và ngân sách mô hình không đổi.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`docs/api/openapi.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
