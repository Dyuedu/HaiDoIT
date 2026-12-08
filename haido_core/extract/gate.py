"""Cổng gọi mô hình duy nhất (`AD-9`, #350) cho mọi lần gọi LLM ở thời điểm người dùng gửi yêu cầu.

Chỉ cho phép gọi Claude (Anthropic). Model, phiên bản prompt, mức suy nghĩ và trần token lấy từ
`config/extract.toml` (có `extract_config_version`) và được ghi lại cùng kết quả. Biến môi trường chỉ
mang khóa API và địa chỉ gốc (để thử). Không ghi log và không lưu văn bản CV/tin tuyển dụng.
"""

from __future__ import annotations

import json
import os
import time
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

from haido_core.extract_budget import complete_usage, request_token_bound, reserve_usage
from haido_core.vocab.skills import seed_version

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
    connect_timeout_seconds: float | None = None
    """Trần chờ kết nối riêng; `None` thì bằng `timeout_seconds` (như đường cố vấn, vốn chỉ có một trần cho mọi pha)."""


@dataclass(frozen=True, slots=True)
class GateResponse:
    """Kết quả từ cổng gọi mô hình kèm dấu vết model, prompt_version, phiên bản config và số token (#108 AC6)."""

    text: str
    model: str
    prompt_version: str
    config_version: str
    input_tokens: int | None = None
    """Token vào nhà cung cấp báo (gồm token ghi và đọc cache); `None` khi không có `usage` (kể cả `llm_caller` của test)."""
    output_tokens: int | None = None


LlmCaller = Callable[[str, str], str]


def _required_str(raw: dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"config/extract.toml: {key} phải là chuỗi không rỗng.")
    return value.strip()


_SECTION_KEYS = frozenset({"model", "prompt_version", "effort", "max_tokens", "timeout_seconds", "connect_timeout_seconds"})


def load_gate_config(path: Path | None = None, *, section: str | None = None) -> ExtractGateConfig:
    """Đọc cấu hình cổng extract từ file có phiên bản; khóa API và địa chỉ gốc lấy từ biến môi trường.

    `section` (ví dụ `posting_read`, #232) là bảng con của file: các khóa `model`, `prompt_version`, `effort`, `max_tokens`,
    `timeout_seconds` trong bảng đó ghi đè khóa cùng tên ở gốc, nên một cổng phục vụ nhiều đường gọi mà mỗi đường có prompt
    và thời gian chờ riêng. `provider` và `extract_config_version` luôn lấy ở gốc.
    """
    raw = tomllib.loads((path or DEFAULT_EXTRACT_CONFIG_PATH).read_text(encoding="utf-8"))
    if section is not None:
        table = raw.get(section)
        if not isinstance(table, dict):
            raise ValueError(f"config/extract.toml: thiếu bảng [{section}].")
        unknown = set(table) - _SECTION_KEYS
        if unknown:
            raise ValueError(f"config/extract.toml: [{section}] có khóa lạ {sorted(unknown)}.")
        raw = {**raw, **table}
    effort = _required_str(raw, "effort")
    if effort not in _EFFORTS:
        raise ValueError(f"config/extract.toml: effort phải là một trong {sorted(_EFFORTS)}.")
    max_tokens = raw.get("max_tokens")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 256 <= max_tokens <= 64000:
        raise ValueError("config/extract.toml: max_tokens phải là số nguyên từ 256 đến 64000.")
    timeout = raw.get("timeout_seconds", 14.0)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 1 <= timeout <= 60:
        raise ValueError("config/extract.toml: timeout_seconds phải trong khoảng 1 đến 60.")
    connect = raw.get("connect_timeout_seconds") if section is not None else None
    if connect is not None and (isinstance(connect, bool) or not isinstance(connect, (int, float)) or not 0 < connect <= timeout):
        raise ValueError("config/extract.toml: connect_timeout_seconds phải lớn hơn 0 và không quá timeout_seconds.")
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
        connect_timeout_seconds=None if connect is None else float(connect),
    )


def call_claude_through_gate(
    system_prompt: str,
    user_prompt: str,
    cfg: ExtractGateConfig,
    *,
    llm_caller: LlmCaller | None = None,
    transport: httpx.BaseTransport | None = None,
    output_schema: dict[str, Any] | None = None,
    total_deadline_seconds: float | None = None,
    channel: str = "cv",
) -> GateResponse:
    """Gọi Claude qua cổng duy nhất; chặn mọi provider khác.

    `output_schema` (JSON Schema, #232) bật structured outputs: gửi `output_config.format = {type: json_schema, schema}` cùng
    `effort`. Schema phải tuân giới hạn của API: mọi object có `additionalProperties: false`, không có ràng buộc số
    (`minimum`, `maximum`, `multipleOf`). `llm_caller` (test) không nhận schema.

    `total_deadline_seconds` (#238) là hạn của cả lần gọi: `httpx.Timeout` chỉ chặn từng pha (một máy chủ nhỏ giọt từng byte không
    bao giờ làm nổ nó), nên khi có hạn này phản hồi được đọc theo khối và quá hạn thì ném `httpx.ReadTimeout`. `None` (đường cố vấn)
    giữ cách gọi cũ.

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

    output_config: dict[str, Any] = {"effort": cfg.effort}
    if output_schema is not None:
        output_config["format"] = {"type": "json_schema", "schema": output_schema}
    # Trần kết nối riêng (chỉ đường đọc tin dán đặt) để tổng thời gian không vượt xa `timeout_seconds` (#238).
    connect = cfg.connect_timeout_seconds if cfg.connect_timeout_seconds is not None else cfg.timeout_seconds
    timeout = httpx.Timeout(cfg.timeout_seconds, connect=connect)
    headers = {
        "x-api-key": cfg.api_key,
        "anthropic-version": ANTHROPIC_VERSION,
        "content-type": "application/json",
    }
    body = {
        "model": cfg.model,
        "max_tokens": cfg.max_tokens,
        "output_config": output_config,
        "system": system_prompt,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    reservation = reserve_usage(
        channel, cfg.model, cfg.prompt_version, seed_version(),
        input_bound=request_token_bound(system_prompt, user_prompt, json.dumps(output_schema or {})),
        max_tokens=cfg.max_tokens,
    )
    url = f"{cfg.base_url}/v1/messages"
    with httpx.Client(timeout=timeout, transport=transport) as client:
        if total_deadline_seconds is None:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            payload = resp.json()
        else:
            payload = _post_with_deadline(client, url, headers, body, total_deadline_seconds)
    usage = payload.get("usage") or {}
    input_tokens = usage.get("input_tokens")
    if isinstance(input_tokens, int):
        input_tokens += int(usage.get("cache_creation_input_tokens") or 0) + int(usage.get("cache_read_input_tokens") or 0)
    else:
        input_tokens = None
    output_tokens = usage.get("output_tokens") if isinstance(usage.get("output_tokens"), int) else None
    complete_usage(reservation, input_tokens=input_tokens, output_tokens=output_tokens)
    if payload.get("stop_reason") == "refusal":
        raise GateRefusalError("Model từ chối yêu cầu.")
    blocks = payload.get("content", [])
    text = "\n".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")
    return GateResponse(
        text=text,
        model=str(payload.get("model") or cfg.model),
        prompt_version=cfg.prompt_version,
        config_version=cfg.config_version,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
    )


def _post_with_deadline(
    client: httpx.Client, url: str, headers: dict[str, str], body: dict[str, Any], deadline_seconds: float
) -> Any:
    """POST rồi đọc phản hồi theo khối; quá `deadline_seconds` (kể từ lúc gọi) thì ném `httpx.ReadTimeout`."""
    end = time.monotonic() + deadline_seconds
    chunks: list[bytes] = []
    with client.stream("POST", url, headers=headers, json=body) as resp:
        resp.raise_for_status()
        for chunk in resp.iter_bytes():
            chunks.append(chunk)
            if time.monotonic() > end:
                raise httpx.ReadTimeout("Quá hạn tổng của lần gọi.", request=resp.request)
        if time.monotonic() > end:
            raise httpx.ReadTimeout("Quá hạn tổng của lần gọi.", request=resp.request)
    return json.loads(b"".join(chunks))
