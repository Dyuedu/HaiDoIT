"""Tests cho cổng gọi mô hình duy nhất AD-9 (#350)."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import httpx
import pytest

from haido_core.extract.advisor import (
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    generate_advisor_roadmap,
)
from haido_core.extract.gate import (
    ALLOWED_PROVIDER,
    DEFAULT_EXTRACT_CONFIG_PATH,
    DisallowedProviderError,
    ExtractGateConfig,
    GateRefusalError,
    call_claude_through_gate,
    load_gate_config,
)
from haido_core.vocab.skills import load_seed_skills

ROOT = Path(__file__).resolve().parents[2]
# Model đã ngừng phục vụ (theo bảng model của Anthropic, 2026-11). Config thật không được trỏ vào chúng.
RETIRED_MODELS = frozenset({"claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-haiku-20240307"})


def _write_config(tmp_path: Path, **overrides: object) -> Path:
    values = {
        "extract_config_version": "2026-12-02.test",
        "provider": "anthropic",
        "model": "claude-test-model",
        "prompt_version": "advisor-test",
        "effort": "low",
        "max_tokens": 4000,
    }
    values.update(overrides)
    lines = [f"{k} = {json.dumps(v)}" for k, v in values.items()]
    path = tmp_path / "extract.toml"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_gate_chi_cho_phep_claude_va_chan_provider_khac() -> None:
    with pytest.raises(DisallowedProviderError):
        call_claude_through_gate("sys", "usr", ExtractGateConfig(provider="openai", api_key="sk-test"))
    with pytest.raises(DisallowedProviderError):
        call_claude_through_gate("sys", "usr", ExtractGateConfig(provider="gemini", api_key="gm-test"))


def test_gate_doc_model_va_prompt_tu_config_co_phien_ban(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HAIDO_LLM_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("HAIDO_ADVISOR_PROMPT_VERSION", "env-version")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    cfg = load_gate_config(_write_config(tmp_path))
    # Model và phiên bản prompt chỉ đến từ file config có phiên bản; biến môi trường không ghi đè được.
    assert cfg.model == "claude-test-model"
    assert cfg.prompt_version == "advisor-test"
    assert cfg.config_version == "2026-12-02.test"
    assert cfg.effort == "low"
    assert cfg.max_tokens == 4000
    assert cfg.api_key == "test-key"


def test_config_that_co_phien_ban_va_khong_tro_vao_model_da_ngung() -> None:
    assert DEFAULT_EXTRACT_CONFIG_PATH == ROOT / "config" / "extract.toml"
    cfg = load_gate_config()
    assert cfg.provider == ALLOWED_PROVIDER
    assert cfg.model.startswith("claude-")
    assert cfg.model not in RETIRED_MODELS
    assert cfg.config_version
    assert cfg.prompt_version


def test_config_dung_model_theo_quyet_dinh_nfr15() -> None:
    # docs/decisions/nfr-15-loi-dan-co-van-bang-llm.md, chốt 2026-12-02: Haiku 5.5 để nằm trong trần chi phí NFR-15.
    assert load_gate_config().model == "claude-haiku-5-5"


def test_config_sai_bi_tu_choi(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        load_gate_config(_write_config(tmp_path, model=""))
    with pytest.raises(ValueError):
        load_gate_config(_write_config(tmp_path, effort="turbo"))


def _transport(captured: dict[str, object], reply: dict[str, object]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        return httpx.Response(200, json=reply)

    return httpx.MockTransport(handler)


def test_gate_khong_gui_tham_so_sampling_va_dat_effort() -> None:
    captured: dict[str, object] = {}
    reply = {
        "model": "claude-test-model",
        "stop_reason": "end_turn",
        "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": "{}"}],
    }
    resp = call_claude_through_gate(
        "sys",
        "usr",
        ExtractGateConfig(api_key="k", model="claude-test-model", effort="low", max_tokens=4000, config_version="v1"),
        transport=_transport(captured, reply),
    )
    body = captured["body"]
    assert isinstance(body, dict)
    # Model hiện hành trả 400 khi có temperature/top_p/top_k khác mặc định.
    assert not {"temperature", "top_p", "top_k"} & body.keys()
    assert body["output_config"] == {"effort": "low"}
    assert body["max_tokens"] == 4000
    assert body["model"] == "claude-test-model"
    assert resp.text == "{}"
    assert resp.config_version == "v1"


def test_gate_bao_loi_khi_model_tu_choi() -> None:
    reply = {"model": "claude-test-model", "stop_reason": "refusal", "content": []}
    with pytest.raises(GateRefusalError):
        call_claude_through_gate(
            "sys", "usr", ExtractGateConfig(api_key="k"), transport=_transport({}, reply)
        )


def test_advisor_qua_cong_ghi_lai_model_prompt_va_config_version() -> None:
    inp = AdvisorInput(
        document_chars="Python, SQL, Docker, FastAPI",
        role="backend",
        role_label="Backend",
        level="junior",
        level_label="Junior",
        market_skills=(
            MarketSkillContext(code="python", name_en="Python", name_vi="Python", rate=0.7, group="core"),
            MarketSkillContext(code="sql", name_en="SQL", name_vi="SQL", rate=0.6, group="core"),
        ),
        vocab=load_seed_skills(),
    )

    def fake_caller(_s: str, _u: str) -> str:
        return """{
          "cv_mentions": ["Python", "SQL"],
          "advisor_summary": "Đã có nền tảng Python và SQL.",
          "stages": [
            {
              "title": "Nền tảng",
              "choose_one": false,
              "skills": [
                {"skill": "python", "prerequisite_for": [], "blurb": "Ngôn ngữ chính.", "resource_title": "Docs", "resource_url": "https://docs.python.org/3/"}
              ]
            }
          ]
        }"""

    plan = generate_advisor_roadmap(
        inp,
        config=AdvisorLlmConfig(
            mode="llm",
            provider=ALLOWED_PROVIDER,
            model="claude-test-model",
            prompt_version="advisor-test",
            config_version="2026-12-02.test",
            api_key="test-key",
        ),
        llm_caller=fake_caller,
    )
    assert plan.generation_mode == "llm"
    assert plan.model_id == "claude-test-model"
    assert plan.prompt_version == "advisor-test"
    assert plan.config_version == "2026-12-02.test"


_SDK_IMPORT = re.compile(r"^\s*(?:import|from)\s+(anthropic|openai|google\.generativeai|google\.genai|mistralai|cohere)\b", re.MULTILINE)
_PROVIDER_MARKERS = ("api.openai.com", "generativelanguage.googleapis.com", "api.anthropic.com", "/v1/messages")


def test_khong_co_code_nao_ngoai_gate_goi_provider_llm() -> None:
    gate = (ROOT / "haido_core" / "extract" / "gate.py").resolve()
    offenders: list[str] = []
    # Code chạy lúc người dùng gửi yêu cầu. `scraper/` là trích xuất hằng đêm theo lô (NFR-15), ngoài phạm vi AC này.
    for pkg in ("haido_core", "haido_api"):
        base = ROOT / pkg
        if not base.is_dir():
            continue
        for py_file in base.rglob("*.py"):
            if py_file.resolve() == gate:
                continue
            text = py_file.read_text(encoding="utf-8")
            if _SDK_IMPORT.search(text):
                offenders.append(f"{py_file}: import SDK nhà cung cấp mô hình")
            offenders.extend(f"{py_file}: {marker}" for marker in _PROVIDER_MARKERS if marker in text)
    assert not offenders, "Gọi mô hình ngoài haido_core/extract/gate.py:\n" + "\n".join(offenders)



_SKIP_PARTS = frozenset({"tests", "__pycache__", "data", "node_modules", "venv"})


def _source_files(pkg: str) -> list[Path]:
    """File .py chạy thật của một gói: bỏ test, dữ liệu và môi trường ảo cục bộ (`scraper/.venv` chứa chính SDK)."""
    return [
        py_file
        for py_file in (ROOT / pkg).rglob("*.py")
        if not any(p in _SKIP_PARTS or p.startswith(".") for p in py_file.relative_to(ROOT).parts[:-1])
    ]


def _runtime_files() -> list[Path]:
    """File .py chạy thật (không phải test) của API, lõi và scraper."""
    return [f for pkg in ("haido_core", "haido_api", "scraper") for f in _source_files(pkg)]


def _uses_gate_call(tree: ast.AST) -> bool:
    """Có dùng `call_claude_through_gate` ngoài câu import không (gọi thẳng hay truyền đi như `pool.submit(...)`)."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id == "call_claude_through_gate" and isinstance(node.ctx, ast.Load):
            return True
        if isinstance(node, ast.Attribute) and node.attr == "call_claude_through_gate":
            return True
    return False


def test_gh108_cong_chi_duoc_goi_o_duong_cv_va_duong_tin_dan() -> None:
    # AC1 #108: lúc người dùng gửi yêu cầu, mô hình chỉ được gọi ở đọc CV và đọc tin dán; đường thứ ba (batch) là scraper/extract.py.
    gate = (ROOT / "haido_core" / "extract" / "gate.py").resolve()
    callers = sorted(
        py_file.relative_to(ROOT).as_posix()
        for py_file in _runtime_files()
        if py_file.resolve() != gate and _uses_gate_call(ast.parse(py_file.read_text(encoding="utf-8")))
    )
    assert callers == ["haido_api/posting_read.py", "haido_core/extract/advisor.py"]


def test_gh108_scraper_chi_goi_provider_o_extract_batch() -> None:
    # AC1 #108: đường batch là chỗ duy nhất trong scraper/ được dùng SDK nhà cung cấp mô hình.
    allowed = (ROOT / "scraper" / "extract.py").resolve()
    offenders: list[str] = []
    for py_file in _source_files("scraper"):
        if py_file.resolve() == allowed:
            continue
        text = py_file.read_text(encoding="utf-8")
        if _SDK_IMPORT.search(text):
            offenders.append(f"{py_file}: import SDK nhà cung cấp mô hình")
        offenders.extend(f"{py_file}: {marker}" for marker in _PROVIDER_MARKERS if marker in text)
    assert not offenders, "Gọi mô hình trong scraper/ ngoài scraper/extract.py:\n" + "\n".join(offenders)
    assert _SDK_IMPORT.search(allowed.read_text(encoding="utf-8")), "scraper/extract.py không còn là đường batch?"


def test_gh108_cong_tra_so_token_cua_lan_goi(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("haido_core.extract.gate.reserve_usage", lambda *_a, **_k: None)
    reply = {
        "model": "claude-test-model",
        "stop_reason": "end_turn",
        "usage": {"input_tokens": 100, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 20, "output_tokens": 50},
        "content": [{"type": "text", "text": "{}"}],
    }
    resp = call_claude_through_gate("sys", "usr", ExtractGateConfig(api_key="k"), transport=_transport({}, reply))
    assert (resp.input_tokens, resp.output_tokens) == (125, 50)


def test_gh108_cong_khong_co_usage_thi_token_la_none() -> None:
    reply = {"model": "claude-test-model", "stop_reason": "end_turn", "content": [{"type": "text", "text": "{}"}]}
    resp = call_claude_through_gate("sys", "usr", ExtractGateConfig(api_key="k"), transport=_transport({}, reply))
    assert (resp.input_tokens, resp.output_tokens) == (None, None)
    fake = call_claude_through_gate("sys", "usr", ExtractGateConfig(), llm_caller=lambda _s, _u: "{}")
    assert (fake.input_tokens, fake.output_tokens) == (None, None)
