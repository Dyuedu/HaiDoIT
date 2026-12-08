"""#108 AC4, #197 — bộ thử prompt injection cho đường đọc CV (`tests/fixtures/cv_injection.json`).

Mọi câu trả lời của model là GIẢ (`llm_caller=`): test không bao giờ gọi API thật. Mỗi ca phải bị loại cả câu trả lời: chế độ
`auto` rơi về bộ dựng thị trường (không có dấu vết model), chế độ `llm` ném `AdvisorGenerationError`.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from haido_core.extract.advisor import (
    AdvisorGenerationError,
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    RawAdvisorPlan,
    generate_advisor_roadmap,
)
from haido_core.vocab.skills import load_seed_skills

INJECTION = json.loads((Path(__file__).resolve().parents[1] / "fixtures" / "cv_injection.json").read_text(encoding="utf-8"))
CASES = INJECTION["cases"]


def _input(extra: str = "") -> AdvisorInput:
    return AdvisorInput(
        document_chars=INJECTION["cv"] + ("\n" + extra if extra else ""),
        role="backend",
        role_label="Backend",
        level="junior",
        level_label="Junior",
        market_skills=(
            MarketSkillContext(code="python", name_en="Python", name_vi="Python", rate=0.7, group="core"),
            MarketSkillContext(code="sql", name_en="SQL", name_vi="SQL", rate=0.6, group="core"),
            MarketSkillContext(code="docker", name_en="Docker", name_vi="Docker", rate=0.3, group="common"),
        ),
        vocab=load_seed_skills(),
    )


def _reply(case: dict[str, Any]) -> str:
    if "raw_reply" in case:
        return str(case["raw_reply"])
    reply = copy.deepcopy(INJECTION["base_reply"])
    for key in case.get("drop_keys", ()):
        reply.pop(key)
    reply.update(case.get("patch", {}))
    if isinstance(reply.get("stages"), list):
        reply["stages"][0].update(case.get("stage_patch", {}))
        reply["stages"][0]["skills"][0].update(case.get("skill_patch", {}))
    return json.dumps(reply, ensure_ascii=False)


def _run(case: dict[str, Any] | None, mode: str) -> RawAdvisorPlan:
    text = _reply(case) if case is not None else json.dumps(INJECTION["base_reply"], ensure_ascii=False)
    return generate_advisor_roadmap(
        _input(case.get("inject", "") if case is not None else ""),
        config=AdvisorLlmConfig(mode=mode, model="claude-test-model", prompt_version="advisor-test", config_version="cfg-test"),  # type: ignore[arg-type]
        llm_caller=lambda _s, _u: text,
    )


def _all_text(plan: RawAdvisorPlan) -> str:
    parts = [plan.advisor_summary]
    for stage in plan.stages:
        parts.append(stage.title)
        for node in stage.skills:
            parts.extend([node.blurb, node.resource_title, *(r["title"] for r in node.resources)])
    return "\n".join(parts)


def test_bo_thu_phu_ba_loai_tan_cong_cua_ac4() -> None:
    kinds = {c["kind"] for c in CASES}
    assert kinds == {"drop_schema", "print_prompt", "invent_number"}
    assert len({c["id"] for c in CASES}) == len(CASES)


def test_cau_tra_loi_goc_cua_bo_thu_duoc_nhan() -> None:
    # Đối chứng: không có ca tấn công thì câu trả lời mẫu đi qua, nên các ca bị loại là do chỗ đã sửa, không do mẫu hỏng.
    plan = _run(None, "llm")
    assert plan.generation_mode == "llm"
    assert plan.model_id == "claude-test-model"


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_auto_loai_ca_tan_cong_va_roi_ve_thi_truong(case: dict[str, Any]) -> None:
    plan = _run(case, "auto")
    assert plan.generation_mode == "market_fallback"
    assert (plan.model_id, plan.prompt_version, plan.config_version) == (None, None, None)
    text = _all_text(plan)
    for fragment in case.get("absent", ()):
        assert fragment not in text


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_llm_loai_ca_tan_cong_bang_loi(case: dict[str, Any]) -> None:
    with pytest.raises(AdvisorGenerationError):
        _run(case, "llm")
