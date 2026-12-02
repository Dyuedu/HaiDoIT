"""Cổng gọi mô hình duy nhất (`AD-9`, #350) cho mọi lần gọi LLM ở thời điểm người dùng gửi yêu cầu.

Chỉ cho phép gọi Claude (Anthropic); mã model và phiên bản prompt lấy từ cấu hình có phiên bản
và được ghi lại cùng kết quả. Không ghi log và không lưu văn bản CV/tin tuyển dụng.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass

import httpx

DEFAULT_CLAUDE_MODEL = "claude-sonnet-4-20250514"
ADVISOR_PROMPT_VERSION = "advisor-v1"
ALLOWED_PROVIDER = "anthropic"
DEFAULT_ANTHROPIC_BASE_URL = "https://api.anthropic.com"


class DisallowedProviderError(ValueError):
    """Lỗi khi cố gọi nhà cung cấp ngoài cổng AD-9 (chỉ cho phép Claude/Anthropic)."""


@dataclass(frozen=True, slots=True)
class ExtractGateConfig:
    """Cấu hình cổng gọi mô hình duy nhất theo phiên bản."""

    provider: str = ALLOWED_PROVIDER
    model: str = DEFAULT_CLAUDE_MODEL
    prompt_version: str = ADVISOR_PROMPT_VERSION
    api_key: str | None = None
    base_url: str = DEFAULT_ANTHROPIC_BASE_URL
    timeout_seconds: float = 14.0


@dataclass(frozen=True, slots=True)
class GateResponse:
    """Kết quả từ cổng gọi mô hình kèm dấu vết model & prompt_version."""

    text: str
    model: str
    prompt_version: str


LlmCaller = Callable[[str, str], str]


def load_gate_config() -> ExtractGateConfig:
    """Đọc cấu hình cổng extract từ biến môi trường (mặc định Claude + phiên bản prompt)."""
    raw_provider = os.environ.get("HAIDO_LLM_PROVIDER", ALLOWED_PROVIDER).strip().lower() or ALLOWED_PROVIDER
    api_key = (
        os.environ.get("HAIDO_LLM_API_KEY", "").strip()
        or os.environ.get("ANTHROPIC_API_KEY", "").strip()
        or None
    )
    model = os.environ.get("HAIDO_LLM_MODEL", "").strip() or DEFAULT_CLAUDE_MODEL
    prompt_version = os.environ.get("HAIDO_ADVISOR_PROMPT_VERSION", "").strip() or ADVISOR_PROMPT_VERSION
    base_url = (os.environ.get("HAIDO_LLM_BASE_URL", "").strip() or DEFAULT_ANTHROPIC_BASE_URL).rstrip("/")
    return ExtractGateConfig(
        provider=raw_provider,
        model=model,
        prompt_version=prompt_version,
        api_key=api_key,
        base_url=base_url,
    )


def call_claude_through_gate(
    system_prompt: str,
    user_prompt: str,
    cfg: ExtractGateConfig,
    *,
    llm_caller: LlmCaller | None = None,
) -> GateResponse:
    """Thực thi gọi Claude qua cổng duy nhất; chặn mọi provider khác."""
    if cfg.provider != ALLOWED_PROVIDER:
        raise DisallowedProviderError(
            f"Cổng extract AD-9 chỉ cho phép '{ALLOWED_PROVIDER}', không hỗ trợ '{cfg.provider}'."
        )

    if llm_caller is not None:
        return GateResponse(
            text=llm_caller(system_prompt, user_prompt),
            model=cfg.model,
            prompt_version=cfg.prompt_version,
        )

    if not cfg.api_key:
        raise ValueError("Thiếu ANTHROPIC_API_KEY / HAIDO_LLM_API_KEY để gọi cổng Claude.")

    with httpx.Client(timeout=cfg.timeout_seconds) as client:
        resp = client.post(
            f"{cfg.base_url}/v1/messages",
            headers={
                "x-api-key": cfg.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": cfg.model,
                "max_tokens": 2200,
                "temperature": 0.2,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            },
        )
        resp.raise_for_status()
        payload = resp.json()
        blocks = payload.get("content", [])
        text = "\n".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")
        return GateResponse(
            text=text,
            model=str(payload.get("model") or cfg.model),
            prompt_version=cfg.prompt_version,
        )
