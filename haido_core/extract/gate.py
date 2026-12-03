"""Cổng gọi mô hình duy nhất (`AD-9`, #350) cho mọi lần gọi LLM ở thời điểm người dùng gửi yêu cầu.

Chỉ cho phép gọi Claude (Anthropic). Model, phiên bản prompt, mức suy nghĩ và trần token lấy từ
`config/extract.toml` (có `extract_config_version`) và được ghi lại cùng kết quả. Biến môi trường chỉ
mang khóa API và địa chỉ gốc (để thử). Không ghi log và không lưu văn bản CV/tin tuyển dụng.
"""

from __future__ import annotations

import os
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

DEFAULT_EXTRACT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "extract.toml"
ALLOWED_PROVIDER = "anthropic"
DEFAULT_ANTHROPIC_BASE_URL = "https://api.anthropic.com"
ANTHROPIC_VERSION = "2023-06-01"
_EFFORTS = frozenset({"low", "medium", "high"})


class DisallowedProviderError(ValueError):
    """Lỗi khi cố gọi nhà cung cấp ngoài cổng AD-9 (chỉ cho phép Claude/Anthropic)."""


class GateRefusalError(RuntimeError):
    """Model từ chối trả lời (`stop_reason = refusal`); người gọi rơi về bộ dựng không dùng model."""


@dataclass(frozen=True, slots=True)
class ExtractGateConfig:
    """Cấu hình cổng gọi mô hình duy nhất theo phiên bản."""

    provider: str = ALLOWED_PROVIDER
    model: str = ""
    prompt_version: str = ""
    config_version: str = ""
    effort: str = "low"
    max_tokens: int = 8000
    api_key: str | None = None
    base_url: str = DEFAULT_ANTHROPIC_BASE_URL
    timeout_seconds: float = 14.0


@dataclass(frozen=True, slots=True)
class GateResponse:
    """Kết quả từ cổng gọi mô hình kèm dấu vết model, prompt_version và phiên bản config."""

    text: str
    model: str
    prompt_version: str
    config_version: str


LlmCaller = Callable[[str, str], str]


def _required_str(raw: dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"config/extract.toml: {key} phải là chuỗi không rỗng.")
    return value.strip()


def load_gate_config(path: Path | None = None) -> ExtractGateConfig:
    """Đọc cấu hình cổng extract từ file có phiên bản; khóa API và địa chỉ gốc lấy từ biến môi trường."""
    raw = tomllib.loads((path or DEFAULT_EXTRACT_CONFIG_PATH).read_text(encoding="utf-8"))
    effort = _required_str(raw, "effort")
    if effort not in _EFFORTS:
        raise ValueError(f"config/extract.toml: effort phải là một trong {sorted(_EFFORTS)}.")
    max_tokens = raw.get("max_tokens")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 256 <= max_tokens <= 64000:
        raise ValueError("config/extract.toml: max_tokens phải là số nguyên từ 256 đến 64000.")
    timeout = raw.get("timeout_seconds", 14.0)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 60:
        raise ValueError("config/extract.toml: timeout_seconds phải trong khoảng 1 đến 60.")
    api_key = (
        os.environ.get("HAIDO_LLM_API_KEY", "").strip() or os.environ.get("ANTHROPIC_API_KEY", "").strip() or None
    )
    base_url = (os.environ.get("HAIDO_LLM_BASE_URL", "").strip() or DEFAULT_ANTHROPIC_BASE_URL).rstrip("/")
    return ExtractGateConfig(
        provider=_required_str(raw, "provider").lower(),
        model=_required_str(raw, "model"),
        prompt_version=_required_str(raw, "prompt_version"),
        config_version=_required_str(raw, "extract_config_version"),
        effort=effort,
        max_tokens=max_tokens,
        api_key=api_key,
        base_url=base_url,
        timeout_seconds=float(timeout),
    )


def call_claude_through_gate(
    system_prompt: str,
    user_prompt: str,
    cfg: ExtractGateConfig,
    *,
    llm_caller: LlmCaller | None = None,
    transport: httpx.BaseTransport | None = None,
) -> GateResponse:
    """Gọi Claude qua cổng duy nhất; chặn mọi provider khác.

    Không gửi `temperature`/`top_p`/`top_k`: model hiện hành trả 400 với giá trị khác mặc định.
    """
    if cfg.provider != ALLOWED_PROVIDER:
        raise DisallowedProviderError(
            f"Cổng extract AD-9 chỉ cho phép '{ALLOWED_PROVIDER}', không hỗ trợ '{cfg.provider}'."
        )

    if llm_caller is not None:
        return GateResponse(
            text=llm_caller(system_prompt, user_prompt),
            model=cfg.model,
            prompt_version=cfg.prompt_version,
            config_version=cfg.config_version,
        )

    if not cfg.api_key:
        raise ValueError("Thiếu ANTHROPIC_API_KEY / HAIDO_LLM_API_KEY để gọi cổng Claude.")

    with httpx.Client(timeout=cfg.timeout_seconds, transport=transport) as client:
        resp = client.post(
            f"{cfg.base_url}/v1/messages",
            headers={
                "x-api-key": cfg.api_key,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
            json={
                "model": cfg.model,
                "max_tokens": cfg.max_tokens,
                "output_config": {"effort": cfg.effort},
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            },
        )
        resp.raise_for_status()
        payload = resp.json()
    if payload.get("stop_reason") == "refusal":
        raise GateRefusalError("Model từ chối yêu cầu.")
    blocks = payload.get("content", [])
    text = "\n".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")
    return GateResponse(
        text=text,
        model=str(payload.get("model") or cfg.model),
        prompt_version=cfg.prompt_version,
        config_version=cfg.config_version,
    )
