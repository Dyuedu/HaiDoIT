"""Tests cho cổng gọi mô hình duy nhất AD-9 (#350)."""

from __future__ import annotations

from pathlib import Path

import pytest

from haido_core.extract.advisor import (
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    generate_advisor_roadmap,
)
from haido_core.extract.gate import (
    ADVISOR_PROMPT_VERSION,
    ALLOWED_PROVIDER,
    DEFAULT_CLAUDE_MODEL,
    DisallowedProviderError,
    ExtractGateConfig,
    call_claude_through_gate,
)
from haido_core.vocab.skills import load_seed_skills


def test_gate_chi_cho_phep_claude_va_chan_provider_khac() -> None:
    with pytest.raises(DisallowedProviderError):
        call_claude_through_gate(
            "sys",
            "usr",
            ExtractGateConfig(provider="openai", api_key="sk-test"),
        )
    with pytest.raises(DisallowedProviderError):
        call_claude_through_gate(
            "sys",
            "usr",
            ExtractGateConfig(provider="gemini", api_key="gm-test"),
        )


def test_advisor_qua_cong_ghi_lai_model_va_prompt_version() -> None:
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
          "cv_skills": ["python", "sql"],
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
            model=DEFAULT_CLAUDE_MODEL,
            prompt_version=ADVISOR_PROMPT_VERSION,
            api_key="test-key",
        ),
        llm_caller=fake_caller,
    )
    assert plan.generation_mode == "llm"
    assert plan.model_id == DEFAULT_CLAUDE_MODEL
    assert plan.prompt_version == ADVISOR_PROMPT_VERSION


def test_khong_co_code_nao_ngoai_gate_goi_provider_llm() -> None:
    root = Path(__file__).resolve().parents[2]
    forbidden = ("api.openai.com", "generativelanguage.googleapis.com", "api.anthropic.com")
    for pkg in ("haido_core", "haido_api"):
        for py_file in (root / pkg).rglob("*.py"):
            if py_file.resolve() == (root / "haido_core" / "extract" / "gate.py").resolve():
                continue
            text = py_file.read_text(encoding="utf-8")
            for host in forbidden:
                assert host not in text, f"{py_file} gọi trực tiếp {host} ngoài haido_core/extract/gate.py"
