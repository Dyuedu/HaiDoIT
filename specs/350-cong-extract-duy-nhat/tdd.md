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
