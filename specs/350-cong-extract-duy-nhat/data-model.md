# Data Model: #350

Không đổi bảng, cột hay revision Alembic.

Đổi hợp đồng API: `AdvisorRoadmapData` thêm `extract: {model, prompt_version, config_version} | null` (`docs/api/openapi.json` sinh lại).

File config mới: `config/extract.toml` (`extract_config_version`, `provider`, `model`, `prompt_version`, `effort`, `max_tokens`, `timeout_seconds`). Biến môi trường mới: `HAIDO_TRUSTED_PROXIES`. Bỏ: `HAIDO_LLM_MODEL`, `HAIDO_ADVISOR_PROMPT_VERSION`.

Cập nhật 2026-12-02 (đợt 2): `model = "claude-haiku-5-5"`, `extract_config_version = "2026-12-02.2"`.
