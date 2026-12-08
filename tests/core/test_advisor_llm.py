"""TDD cho haido_core.extract.advisor: trích kỹ năng CV + tổng hợp lộ trình roadmap.sh từ JD và LLM."""

import json
import logging
from dataclasses import replace

import httpx
import pytest

from haido_core.extract import gate as gate_module
from haido_core.extract.advisor import (
    AdvisorGenerationError,
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    generate_advisor_roadmap,
)
from haido_core.extract_budget import BudgetExhausted
from haido_core.vocab.skills import load_seed_skills, seed_version


def _sample_market_skills() -> tuple[MarketSkillContext, ...]:
    return (
        MarketSkillContext(code="java", name_en="Java", name_vi="Java", rate=0.68, group="core"),
        MarketSkillContext(code="sql", name_en="SQL", name_vi="SQL", rate=0.62, group="core"),
        MarketSkillContext(code="spring_boot", name_en="Spring Boot", name_vi="Spring Boot", rate=0.54, group="core"),
        MarketSkillContext(code="docker", name_en="Docker", name_vi="Docker", rate=0.35, group="core"),
        MarketSkillContext(code="redis", name_en="Redis", name_vi="Redis", rate=0.22, group="common"),
        MarketSkillContext(code="kubernetes", name_en="Kubernetes", name_vi="Kubernetes", rate=0.14, group="common"),
    )


def _sample_input(doc: str = "Kinh nghiệm Java, SQL, Git và PostgreSQL. Đã làm REST API.") -> AdvisorInput:
    return AdvisorInput(
        document_chars=doc,
        role="backend",
        role_label="Backend",
        level="mid",
        level_label="Mid",
        market_skills=_sample_market_skills(),
        vocab=load_seed_skills(),
        known_have=("git",),
    )


def test_advisor_offline_fallback_trich_ky_nang_va_dung_lo_trinh_cho_moi_vai_tro_cap_bac() -> None:
    inp = AdvisorInput(
        document_chars="Tôi biết Python, SQL và học máy cơ bản qua đồ án đại học.",
        role="ai_ml",
        role_label="AI/ML",
        level="junior",
        level_label="Junior",
        market_skills=(
            MarketSkillContext(code="python", name_en="Python", name_vi="Python", rate=0.82, group="core"),
            MarketSkillContext(code="machine_learning", name_en="Machine Learning", name_vi="Học máy", rate=0.61, group="core"),
            MarketSkillContext(code="pytorch", name_en="PyTorch", name_vi="PyTorch", rate=0.42, group="core"),
            MarketSkillContext(code="docker", name_en="Docker", name_vi="Docker", rate=0.24, group="common"),
        ),
        vocab=load_seed_skills(),
        known_have=(),
    )
    plan = generate_advisor_roadmap(inp, config=AdvisorLlmConfig(mode="offline"))
    assert plan.generation_mode == "market_fallback"
    assert "python" in plan.cv_skills
    assert "sql" in plan.cv_skills
    assert "machine_learning" in plan.cv_skills
    assert len(plan.stages) >= 1
    skills_in_stages = [n.skill for st in plan.stages for n in st.skills]
    assert "python" in skills_in_stages
    assert "pytorch" in skills_in_stages
    assert "AI/ML" in plan.advisor_summary
    assert "Junior" in plan.advisor_summary


def test_advisor_llm_mock_hau_kiem_ma_ky_nang_chu_trinh_url_va_tu_cam() -> None:
    def fake_caller(_system: str, _user: str) -> str:
        return """{
  "cv_mentions": ["Java", "unknown_fake_skill", "SQL"],
  "advisor_summary": "Bạn đã có nền tảng Java và SQL. Đừng học Docker vội.",
  "stages": [
    {
      "title": "Nền tảng cốt lõi",
      "choose_one": true,
      "skills": [
        {
          "skill": "java",
          "prerequisite_for": ["spring_boot", "java"],
          "blurb": "Ngôn ngữ chính để phát triển hệ thống backend.",
          "resource_title": "Dev.java",
          "resource_url": "http://insecure.example.com"
        }
      ]
    },
    {
      "title": "Framework & Triển khai",
      "choose_one": false,
      "skills": [
        {
          "skill": "spring_boot",
          "prerequisite_for": ["java", "docker"],
          "blurb": "Framework phổ biến cho dịch vụ Java. Nên học ngay.",
          "resource_title": "Spring Guides",
          "resource_url": "https://spring.io/guides"
        },
        {
          "skill": "docker",
          "prerequisite_for": [],
          "blurb": "Đừng học nếu không thích, hoặc bỏ qua một kỹ năng này.",
          "resource_title": "Docker Docs",
          "resource_url": "https://docs.docker.com/get-started/"
        },
        {
          "skill": "invalid_skill_xyz",
          "prerequisite_for": [],
          "blurb": "Không hợp lệ",
          "resource_title": "Bad",
          "resource_url": "https://example.com"
        }
      ]
    }
  ]
}"""

    plan = generate_advisor_roadmap(
        _sample_input(),
        config=AdvisorLlmConfig(mode="llm", provider="anthropic", api_key="test-key"),
        llm_caller=fake_caller,
    )
    assert plan.generation_mode == "llm"
    assert plan.cv_skills == ["java", "sql"]
    assert "đừng học" not in plan.advisor_summary.casefold()
    # Chặng 1 chỉ còn 1 kỹ năng hợp lệ -> choose_one tự tắt thành False
    assert plan.stages[0].choose_one is False
    # Mã lạ bị loại
    all_codes = [s.skill for st in plan.stages for s in st.skills]
    assert "invalid_skill_xyz" not in all_codes
    assert all_codes == ["java", "spring_boot", "docker"]
    # Kiểm tra cạnh tiên quyết chỉ đi sang chặng SAU (chặn tự trỏ và trỏ ngược chặng)
    assert plan.stages[0].skills[0].prerequisite_for == ["spring_boot"]
    assert plan.stages[1].skills[0].prerequisite_for == []  # docker cùng chặng 2 nên bị loại khỏi prerequisite_for
    # Link http không an toàn bị đổi sang https hợp lệ
    assert plan.stages[0].skills[0].resource_url.startswith("https://")
    # Câu cấm bị lọc
    assert "đừng học" not in plan.stages[1].skills[1].blurb.casefold()
    assert "bỏ qua một kỹ năng" not in plan.stages[1].skills[1].blurb.casefold()


# ------------------------------------------------------------------ #197: phản hồi sai schema bị loại, không vá


def _reply(**over: object) -> str:
    base: dict[str, object] = {
        "cv_mentions": ["Java", "SQL"],
        "advisor_summary": "CV đã có Java và SQL.",
        "stages": [
            {
                "title": "Nền tảng",
                "choose_one": False,
                "skills": [
                    {
                        "skill": "java",
                        "prerequisite_for": [],
                        "blurb": "Ngôn ngữ chính.",
                        "resource_title": "Dev.java",
                        "resource_url": "https://dev.java/learn/",
                    }
                ],
            }
        ],
    }
    base.update(over)
    return json.dumps(base, ensure_ascii=False)


_BAD_SCHEMA = {
    "not_json": "Đây là lộ trình: học Java rồi Spring Boot.",
    "extra_key": _reply(debug=True),
    "wrong_type": _reply(stages="java"),
}


def _llm_cfg(mode: str) -> AdvisorLlmConfig:
    return AdvisorLlmConfig(mode=mode, model="claude-test-model", prompt_version="advisor-test", config_version="cfg-test")  # type: ignore[arg-type]


@pytest.mark.parametrize("reply", list(_BAD_SCHEMA.values()), ids=list(_BAD_SCHEMA))
def test_gh197_auto_bo_phan_hoi_sai_schema_va_khong_ghi_dau_vet_model(reply: str) -> None:
    plan = generate_advisor_roadmap(_sample_input(), config=_llm_cfg("auto"), llm_caller=lambda _s, _u: reply)
    assert plan.generation_mode == "market_fallback"
    assert (plan.model_id, plan.prompt_version, plan.config_version) == (None, None, None)


@pytest.mark.parametrize("reply", list(_BAD_SCHEMA.values()), ids=list(_BAD_SCHEMA))
def test_gh197_llm_bo_phan_hoi_sai_schema_bang_loi(reply: str) -> None:
    with pytest.raises(AdvisorGenerationError):
        generate_advisor_roadmap(_sample_input(), config=_llm_cfg("llm"), llm_caller=lambda _s, _u: reply)


def _no_network(monkeypatch: pytest.MonkeyPatch, calls: list[httpx.Request]) -> None:
    """Mọi `httpx.Client` của cổng dùng transport giả: test không bao giờ ra mạng."""

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"model": "claude-test-model", "stop_reason": "end_turn", "content": [{"type": "text", "text": _reply()}]})

    real = httpx.Client
    monkeypatch.setattr(gate_module.httpx, "Client", lambda **kw: real(**{**kw, "transport": httpx.MockTransport(handler)}))


@pytest.mark.parametrize("mode", ["auto", "llm"])
def test_gh197_duong_cv_qua_ngan_sach_cua_cong(monkeypatch: pytest.MonkeyPatch, mode: str) -> None:
    calls: list[httpx.Request] = []
    _no_network(monkeypatch, calls)

    def exhausted(*_a: object, **_k: object) -> None:
        raise BudgetExhausted("hết ngân sách")

    monkeypatch.setattr(gate_module, "reserve_usage", exhausted)
    cfg = replace(_llm_cfg(mode), api_key="sk-test-khong-that")
    with pytest.raises(BudgetExhausted):
        generate_advisor_roadmap(_sample_input(), config=cfg)
    assert calls == []  # hết ngân sách thì không gửi yêu cầu nào


def test_gh108_plan_ghi_vocab_va_token_tu_cong(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "model": "claude-test-model",
                "stop_reason": "end_turn",
                "usage": {"input_tokens": 1200, "cache_read_input_tokens": 30, "output_tokens": 410},
                "content": [{"type": "text", "text": _reply()}],
            },
        )

    real = httpx.Client
    monkeypatch.setattr(gate_module.httpx, "Client", lambda **kw: real(**{**kw, "transport": httpx.MockTransport(handler)}))
    monkeypatch.setattr(gate_module, "reserve_usage", lambda *_a, **_k: None)
    plan = generate_advisor_roadmap(_sample_input(), config=replace(_llm_cfg("llm"), api_key="sk-test-khong-that"))
    assert plan.generation_mode == "llm"
    assert (plan.vocab_version, plan.input_tokens, plan.output_tokens) == (seed_version(), 1230, 410)


# ------------------------------------------------------- #108 AC2/AC3: chữ model viết không có số, không có từ cấm


def test_gh108_so_ngoai_ten_cong_nghe_lam_hong_ca_phan_hoi() -> None:
    reply = _reply(advisor_summary="Hơn 30 tin cần Python.")
    assert generate_advisor_roadmap(_sample_input(), config=_llm_cfg("auto"), llm_caller=lambda _s, _u: reply).generation_mode == "market_fallback"
    with pytest.raises(AdvisorGenerationError):
        generate_advisor_roadmap(_sample_input(), config=_llm_cfg("llm"), llm_caller=lambda _s, _u: reply)


def test_gh108_so_trong_ten_cong_nghe_duoc_giu() -> None:
    reply = _reply(advisor_summary="CV đã có Java 17 và SQL.")
    plan = generate_advisor_roadmap(_sample_input(), config=_llm_cfg("llm"), llm_caller=lambda _s, _u: reply)
    assert plan.generation_mode == "llm"
    assert "Java 17" in plan.advisor_summary


@pytest.mark.parametrize("phrase", ["tin giả", "Lừa đảo", "\x74in ma"])
def test_gh108_tu_cam_lam_hong_ca_phan_hoi_khong_bi_viet_lai(phrase: str) -> None:
    reply = _reply(advisor_summary=f"Cẩn thận {phrase} khi ứng tuyển Java.")
    plan = generate_advisor_roadmap(_sample_input(), config=_llm_cfg("auto"), llm_caller=lambda _s, _u: reply)
    assert plan.generation_mode == "market_fallback"
    with pytest.raises(AdvisorGenerationError):
        generate_advisor_roadmap(_sample_input(), config=_llm_cfg("llm"), llm_caller=lambda _s, _u: reply)


# --------------------------------------------------------------------- #108 AC6: log không giữ chữ CV


CV_CANARY = "chuoi-danh-dau-cv"


@pytest.mark.parametrize("reply", [_reply(), "không phải JSON"], ids=["llm", "fallback"])
def test_gh108_log_khong_chua_chu_cv(caplog: pytest.LogCaptureFixture, reply: str) -> None:
    caplog.set_level(logging.DEBUG)
    inp = _sample_input(f"Kinh nghiệm Java, SQL. {CV_CANARY} Nguyễn Văn A, a@example.com")
    generate_advisor_roadmap(inp, config=_llm_cfg("auto"), llm_caller=lambda _s, _u: reply)
    assert caplog.records  # có ghi log (đếm che định danh), nhưng không có chữ CV
    assert CV_CANARY not in caplog.text
    assert "a@example.com" not in caplog.text
