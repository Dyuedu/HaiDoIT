# TDD: Một cổng extract (#350)

**Lệnh test**:

```
uv run pytest tests/core/test_extract_gate.py tests/api/test_gh350_cong_extract.py -q
```

## Danh sách hành vi

1. Gate chặn provider khác Claude.
2. Model, prompt, phiên bản config đọc từ `config/extract.toml`; biến môi trường không ghi đè.
3. Config thật không trỏ vào model đã ngừng; config sai bị từ chối.
4. Request không có tham số sampling, có `output_config.effort`, `max_tokens` của config.
5. `stop_reason = refusal` thành lỗi.
6. Kết quả advisor mang `model_id`, `prompt_version`, `config_version`; API trả `extract` (hoặc `null`).
7. Trần lượt theo IP: 429 + `Retry-After`.
8. `X-Forwarded-For` từ client không tin cậy không mở thêm lượt; sau proxy tin cậy mỗi client một trần.
9. Bộ đếm không phình.
10. Prod khai báo proxy tin cậy; proxy web chuyển tiếp header.
11. Không code nào trong `haido_core/`, `haido_api/` ngoài gate import SDK hay gọi endpoint của nhà cung cấp mô hình.

## Đợt trước (commit `71f506c`, 2026-12-02)

Commit dựng gate không ghi RED/GREEN. Đợt dưới là lần đầu chạy theo TDD.

## RED — Đợt 1 (2026-12-02)

Lần chạy đầu: lỗi lúc collect (`DEFAULT_EXTRACT_CONFIG_PATH` chưa có trong `gate.py`; chưa có `haido_api.rate_limit`). Thêm stub tên (hằng `None`, lớp rỗng) để đo ở mức hành vi. Hai lần sửa lỗi của chính test (tên trường multipart là `cv`; văn bản DOCX quá ngắn bị coi là CV không đọc được; `scraper/.venv` lọt vào phạm vi quét), rồi chạy lại:

**14 fail, 3 pass** (17 test).

- 6 fail ở `test_extract_gate.py`: `load_gate_config()` chưa nhận đường dẫn, `ExtractGateConfig` chưa có `effort`, gate chưa nhận `transport`, `AdvisorLlmConfig` chưa có `config_version`, `DEFAULT_EXTRACT_CONFIG_PATH` là `None`.
- 8 fail ở `test_gh350_cong_extract.py`: `[200, 200, 200]` thay vì `[200, 200, 429]` khi đổi `X-Forwarded-For` (lỗ hổng vượt trần), chưa có trần riêng cho từng client sau proxy, `KeyError: 'extract'` (2 test), `client_ip`/`SlidingWindowLimiter.hit` chưa có, `compose.prod.yml` chưa có `HAIDO_TRUSTED_PROXIES`, `route.ts` chưa chuyển tiếp `x-forwarded-for`.
- 3 pass vì đã đúng từ trước: chặn provider khác, trần cơ bản trả 429, quét provider trong `haido_core`/`haido_api`.

## GREEN — Đợt 1 (2026-12-02)

- `uv run pytest tests/core/test_extract_gate.py tests/api/test_gh350_cong_extract.py tests/core/test_advisor_llm.py tests/api/test_advisor_roadmap.py -q`: **22 passed**.
- `HAIDO_UPDATE_OPENAPI=1 uv run pytest tests/api -q` để sinh lại `docs/api/openapi.json`.
- `uv run pytest -q`: **1566 passed, 368 skipped, 1 warning in 91.89s (0:01:31)**.
- `uv run ruff check .`: sạch (sau khi đổi `re.M` thành `re.MULTILINE`).
- `uv run python tools/gates/check_gates.py`: **10/10 pass**.

## RED — Đợt 2 (2026-12-02): chốt AC4 bằng Haiku 5.5

Lý do: người dùng chốt quyết định NFR-15, chọn `claude-haiku-5-5`. Thêm `test_config_dung_model_theo_quyet_dinh_nfr15`.

`uv run pytest tests/core/test_extract_gate.py -q`: **1 fail, 8 pass**. Lỗi `assert 'claude-sonnet-5-5' == 'claude-haiku-5-5'`.

## GREEN — Đợt 2 (2026-12-02)

- Đổi `config/extract.toml` (`model`, `extract_config_version`) và ghi quyết định vào `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md`.
- `uv run pytest tests/core/test_extract_gate.py -q`: **9 passed in 0.30s**.
- `uv run pytest -q`: **1567 passed, 368 skipped, 1 warning in 77.05s (0:01:17)**. Cổng: 10 gates: 10 pass, 0 skipped (code not present yet), 0 failed. Ruff: All checks passed!.
- Chưa gọi model thật (cần khóa API và tốn phí): chất lượng lời dẫn của Haiku chưa được kiểm trên CV mẫu.

## Đợt #355 (2026-12-02)

Lý do: sửa `haido_core/extract/advisor.py`: văn bản CV qua `redact_cv_text` trước khi dựng prompt gửi cổng extract. Cổng, config, trần lượt và các AC của #350 không đổi.

RED và GREEN: `specs/355-xoa-dinh-danh-cv/tdd.md`.

## Đợt 2026-12-03 (#180, #181): thêm nguồn `city_detail`

Hành vi của issue này không đổi và các AC vẫn đúng. Các file chung bị sửa thêm cho route `city-detail` (xem `specs/180-chi-tiet-thanh-pho/`): `deploy/compose.prod.yml`, `docs/api/openapi.json`, `haido_api/routes/market.py`, `tests/api/test_gh350_cong_extract.py`. Kiểm lại bằng `uv run pytest -q` sau đợt review 2026-12-03: 2532 passed (chạy toàn bộ, kết quả ở `specs/180-chi-tiet-thanh-pho/tdd.md`), `ruff check .` sạch.

## Đợt (2026-12-04): gọn gốc repo của #369

Lý do: `docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md` trỏ `epics.md` sang tag `archive/bmad`. Không đổi hành vi hay AC của issue này.

- GREEN: `uv run pytest -q` → 1937 passed, 369 skipped; `tools/gates/check_gates.py` → 10 pass, 0 skip, 0 fail.

## Đợt #371 (2026-12-05)

Lý do: #371 (DEC-14) bỏ bước giảng viên rà soát nội dung lộ trình và sửa các file chung với issue này. Hành vi và AC của issue này không đổi. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt #234 (2026-12-05)

Lý do: `StatMarket.posting_check` có số thật; sửa chú thích và mô tả 503 ở file chung (`haido_api/stat_market.py`, `routes/market.py`, `market_source.py`, compose) và cổng FR-22. Hành vi và AC của issue này không đổi, nên không có RED mới. Toàn bộ test cũ vẫn xanh (kết quả ở `specs/234-soi-tin-that/tdd.md`).

## Đợt #232 (2026-12-06)

Lý do: #232 dùng cổng này cho tin dán. Sửa `haido_core/extract/gate.py` (tham số `output_schema` gửi `output_config.format`; `load_gate_config(section=)`; thời gian chờ kết nối tối đa 3 giây), `config/extract.toml` (bảng `[posting_read]`; `extract_config_version` tăng sang `2026-12-06.1`) và `haido_api/rate_limit.py` (thêm `POSTING_LIMITER` và `check_posting_rate_limit`; `check_advisor_rate_limit` chạy chung `_enforce`, hành vi không đổi). AC của #350 không đổi: `tests/core/test_extract_gate.py` (đường cố vấn vẫn `output_config == {"effort": "low"}`, `timeout_seconds` 14 giây) và `tests/api/test_gh350_cong_extract.py` giữ xanh. RED/GREEN: `specs/232-doc-tin-mo-hinh/tdd.md`.

## Đợt 2026-12-07

Thêm schema CV và ledger #108 trong cổng thực thi. Phản hồi trace cũ giữ hợp đồng. Đọc specs/108-cong-va-ngan-sach-mo-hinh và specs/197-mo-hinh-doc-cv.

## Đợt 2026-12-07 (#115, review fixes)

Lý do sửa: #115 sửa file mà issue này từng đụng: `config/rules.toml` (`config_version` thành `2026-12-07.1`); `docs/api/openapi.json` (thêm route và schema `language-shares`); `haido_api/routes/market.py` (thêm route `/language-shares`). Hành vi và AC của issue này không đổi.

Test riêng của issue này (file do issue này thêm) không đổi, nên đợt này không có RED hay GREEN riêng của issue này. Các test đó chỉ được chạy lại trong lần chạy toàn bộ cuối đợt và xanh (số liệu ở `specs/115-ngoai-ngu-theo-vai-tro/tdd.md`).

## Đợt 2026-12-07 (#121, DEC-14 sửa)

Lý do: DEC-14 (#371) được người dùng sửa ngày 2026-12-07: mỗi kỹ năng có nhiều tài liệu có phân loại (`kind`, `cost`), cho phép tài liệu trả phí có nhãn; và API ghi `not_on_path` (kỹ năng core/common của ô mà lộ trình chưa có) cho story #121. Đợt này sửa file mà issue này từng đụng (`advisor-roadmap`, `advisor_service`, `extract/advisor.py`, `openapi.json`, `schemas/learning_path`); hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/371-noi-dung-lo-trinh/tdd.md`.

## Đợt 2026-12-08 (#117)

Lý do sửa: #117 sửa file mà issue này từng đụng (file mã/tài liệu: `docs/api/openapi.json` (thêm route và schema `skill-pairs`); `haido_api/routes/market.py` (thêm route `/skill-pairs`)). Hành vi và AC của issue này không đổi. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/117-ky-nang-di-cung/tdd.md`).

## Đợt 2026-12-08 (#118)

Lý do sửa: #118 sửa file mà issue này từng đụng: `docs/api/openapi.json` (thêm route và schema `level-ladder`); `haido_api/routes/market.py` (thêm route `/level-ladder`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. GREEN: các test của issue này xanh trong lần chạy toàn bộ cuối đợt (số liệu ở `specs/118-bac-thang-cap-bac/tdd.md`).

## Đợt 2026-12-08 (#326, #211)

Đợt 2026-12-08 (#326, #211): sửa `docs/api/openapi.json` — chỉ thêm `experience_open`, `city_lead` vào `market-overview` (sinh lại tài liệu/fixture). Hành vi và AC của issue này không đổi. Test riêng của issue này không đổi nên không có RED riêng; GREEN trong lần chạy toàn bộ ở `specs/326-toan-canh-thi-truong/tdd.md`.

## Đợt 2026-12-08 (#196, #203, #204)

Đợt này sửa file mà issue này từng đụng:

- `haido_api/advisor_service.py`: lần chờ mô hình bị chặn trong hạn tổng 15 giây (`model_wait_seconds`) và ghi log `advisor_roadmap_elapsed_ms` không kèm chữ CV.

Hành vi và AC của issue này không đổi, nên không có RED mới. RED/GREEN: `specs/196-doc-cv-phat-hien-scan/tdd.md`, `specs/203-tien-trinh-cv/tdd.md`, `specs/204-kiem-thu-cv-rieng-tu/tdd.md`.

## Đợt 2026-12-08 (#108, #197)

Đợt này sửa file mà issue này từng đụng: `haido_core/extract/advisor.py`: câu trả lời của mô hình có chữ số ngoài tên công nghệ, `%`, từ cấm của #108 AC3 hoặc mảnh system prompt bị bỏ cả câu (auto rơi về bộ dựng thị trường, llm ném `AdvisorGenerationError`) thay vì được viết lại; `RawAdvisorPlan` thêm `vocab_version`, `input_tokens`, `output_tokens`; `haido_core/extract/gate.py`: `GateResponse` thêm `input_tokens`, `output_tokens` lấy từ `usage` (mặc định `None`); `haido_api/schemas/learning_path.py`: `ExtractTrace` thêm `vocab_version` (mặc định `seed_version()`), `input_tokens`, `output_tokens` (mặc định `null`). Hành vi và AC của issue này không đổi; test riêng của issue này không đổi nên không có RED riêng. RED/GREEN: `specs/108-cong-va-ngan-sach-mo-hinh/tdd.md`.

## Đợt 2026-12-08 (#125)

Lý do: #125 sửa `docs/api/openapi.json` (sinh lại; chỉ mô tả của `PostingMarket` đổi). Không thêm test cho issue này. RED: không có (không đổi hành vi của issue này). GREEN: `uv run --frozen pytest -q tests` 2881 passed, 541 skipped (test Postgres bỏ qua vì không có DB); `check_gates.py` 10 pass.

- Đợt 2026-12-08 (#387, #388, #389): sửa `haido_api/routes/market.py`, `config/rules.toml`, `docs/api/openapi.json` cho phần `posting-check` (#387, #388, #389: `next_steps`, `summary`, bảng `[posting_summary]`); hành vi và AC của issue này không đổi.

## Đợt 2026-12-09 (#191)

Lý do sửa: Đợt 2026-12-09 (#191): sửa file chung với issue này (`config/rules.toml`, `docs/api/openapi.json`): thêm lương đăng tuyển đã giải của tin (cột `salary_vnd_month` và `salary_version`, migration 0019; bảng `[salary]` và `config_version` 2026-12-09.1 ở `config/rules.toml`; thước `salary` của `stat_posting_distributions`; `levels[].pay` của thang cấp bậc). Hành vi và AC của issue này không đổi. Không có RED riêng cho issue này vì hành vi và AC không đổi (ngoại lệ ghi ở trên, nếu có); test của issue chạy lại trong ba bộ test của `specs/191-luong-theo-cap/tdd.md` (kết quả GREEN ở đó). Một số test cũ chỉ đổi giá trị mong đợi theo head `0019`, danh sách cột và `n_by_measure`.

## Đợt 2026-12-10 (#191)

Lý do: sửa file chung để lương ở Soi tin theo DEC-10 (thêm `median`, một giá trị so sánh cho tin dán, D3 theo giá trị ấy, ghi chú lương; vòng sửa review cùng ngày thêm `posting_warnings.py` và `posting-signals.ts`). Không đổi hành vi nào của issue này, nên không có RED riêng. GREEN: các bộ test của issue này chạy trong ba phần pytest và vitest của #191, xanh (số ở `specs/191-luong-theo-cap/tdd.md`, đợt 2026-12-10).
