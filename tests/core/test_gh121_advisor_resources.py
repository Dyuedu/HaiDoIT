"""#121 (cố vấn CV): tài liệu phân loại của mỗi nút phải theo cùng luật URL với nội dung lộ trình và schema API."""

import json
from typing import Any

import pytest

from haido_core.domain.resource_url import resource_list_problem, url_key
from haido_core.extract import advisor
from haido_core.extract.advisor import (
    AdvisorInput,
    AdvisorLlmConfig,
    MarketSkillContext,
    build_fallback_plan,
    generate_advisor_roadmap,
)
from haido_core.vocab.skills import load_seed_skills

CURATED_GOOD = {
    "requires": [],
    "blurb": "Một câu.",
    "resources": [
        {"title": "Giới thiệu", "url": "https://en.wikipedia.org/wiki/Git", "kind": "overview", "cost": "free"},
        {"title": "Pro Git", "url": "https://git-scm.com/book/en/v2", "kind": "learn", "cost": "free"},
    ],
}
DOMAINS = ("wikipedia.org", "git-scm.com", "roadmap.sh", "docs.python.org")


@pytest.fixture(autouse=True)
def _curated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(advisor, "_curated_reference_nodes", lambda: {"git": CURATED_GOOD})
    monkeypatch.setattr(advisor, "_curated_domains", lambda: DOMAINS)


def _inp(**over: Any) -> AdvisorInput:
    base: dict[str, Any] = {
        "document_chars": "Python va Git.", "role": "backend", "role_label": "Backend", "level": "entry",
        "level_label": "Entry",
        "market_skills": (
            MarketSkillContext(code="git", name_en="Git", name_vi="Git", rate=0.9, group="core"),
            MarketSkillContext(code="python", name_en="Python", name_vi="Python", rate=0.8, group="core"),
            MarketSkillContext(code="redis", name_en="Redis", name_vi="Redis", rate=0.4, group="common"),
        ),
        "vocab": load_seed_skills(),
    }  # fmt: skip
    return AdvisorInput(**{**base, **over})


def _llm(skill: str, title: str, url: str) -> str:
    return json.dumps(
        {
            "cv_mentions": [],
            "advisor_summary": "Tóm tắt.",
            "stages": [
                {
                    "title": "Chặng",
                    "choose_one": False,
                    "skills": [
                        {
                            "skill": skill,
                            "prerequisite_for": [],
                            "blurb": "Lời dẫn.",
                            "resource_title": title,
                            "resource_url": url,
                        }
                    ],
                }
            ],
        }
    )


def _plan_node(skill: str, title: str, url: str) -> Any:
    plan = generate_advisor_roadmap(
        _inp(),
        config=AdvisorLlmConfig(mode="llm", provider="anthropic", api_key="k"),
        llm_caller=lambda _s, _u: _llm(skill, title, url),
    )
    return plan.stages[0].skills[0]


def _nodes(plan: Any) -> dict[str, Any]:
    return {n.skill: n for st in plan.stages for n in st.skills}


def test_gh121_advisor_nut_co_noi_dung_dung_nguyen_tai_lieu_da_bien_soan() -> None:
    node = _nodes(build_fallback_plan(_inp()))["git"]
    assert list(node.resources) == CURATED_GOOD["resources"]
    assert (node.resource_title, node.resource_url) == ("Pro Git", "https://git-scm.com/book/en/v2")


@pytest.mark.parametrize(
    "bad",
    [
        [{"title": "a", "url": "http://git-scm.com/x", "kind": "learn", "cost": "free"}] * 2,
        [{"title": "a", "url": "https://git-scm.com\\x", "kind": "learn", "cost": "free"},
         {"title": "b", "url": "https://git-scm.com/y", "kind": "practice", "cost": "free"}],
        [{"title": "a", "url": "https://evil.example.com/x", "kind": "learn", "cost": "free"},
         {"title": "b", "url": "https://git-scm.com/y", "kind": "practice", "cost": "free"}],
        [{"title": "a", "url": "https://git-scm.com/x", "kind": "practice", "cost": "free"},
         {"title": "b", "url": "https://git-scm.com/y", "kind": "learn", "cost": "free"}],
        [{"title": "a", "url": "https://git-scm.com/x", "kind": "learn", "cost": "free"}],
        "khong-phai-list",
    ],
)  # fmt: skip
def test_gh121_advisor_noi_dung_bien_soan_sai_thi_dung_du_phong_khong_loi(
    monkeypatch: pytest.MonkeyPatch, bad: object
) -> None:
    monkeypatch.setattr(advisor, "_curated_reference_nodes", lambda: {"git": {**CURATED_GOOD, "resources": bad}})
    node = _nodes(build_fallback_plan(_inp()))["git"]
    assert [r["kind"] for r in node.resources] == ["overview", "learn"]
    assert resource_list_problem(list(node.resources), DOMAINS) is None


def test_gh121_advisor_nut_cua_vai_tro_dang_hoi_thang_nut_chung() -> None:
    own = {**CURATED_GOOD, "resources": [
        {"title": "Của vai trò", "url": "https://git-scm.com/own", "kind": "learn", "cost": "free"},
        {"title": "Thực hành", "url": "https://git-scm.com/own2", "kind": "practice", "cost": "free"},
    ]}  # fmt: skip
    node = _nodes(build_fallback_plan(_inp(reference_nodes={"git": own})))["git"]
    assert node.resources[0]["title"] == "Của vai trò"


def test_gh121_advisor_url_mo_hinh_ngoai_danh_sach_bi_bo() -> None:
    node = _plan_node("redis", "Redis tại chỗ", "https://evil.example.com/redis")
    assert all("evil.example.com" not in r["url"] for r in node.resources)
    assert "evil.example.com" not in node.resource_url


@pytest.mark.parametrize(
    "url", ["https://docs.python.org\\evil.com/x", "https://docs.python.org@evil.com/x", "https://docs.python.org:8443/x"]
)
def test_gh121_advisor_url_mo_hinh_sai_cu_phap_bi_bo(url: str) -> None:
    node = _plan_node("redis", "Redis", url)
    assert all(url != r["url"] for r in node.resources)
    assert resource_list_problem(list(node.resources), DOMAINS) is None


def test_gh121_advisor_url_mo_hinh_hop_le_duoc_giu_la_learn_mien_phi() -> None:
    node = _plan_node("redis", "Tài liệu Redis", "https://docs.python.org/3/redis")
    assert node.resources[-1] == {
        "title": "Tài liệu Redis", "url": "https://docs.python.org/3/redis", "kind": "learn", "cost": "free",
    }  # fmt: skip
    assert resource_list_problem(list(node.resources), DOMAINS) is None


@pytest.mark.parametrize(
    "url",
    [
        "https://en.wikipedia.org/wiki/Special:Search?search=Redis",
        "https://en.wikipedia.org/wiki/Special:Search?search=Redis#x",
        "https://roadmap.sh/search?q=Redis",
        "https://ROADMAP.sh/search?q=Redis",
    ],
)
def test_gh121_advisor_url_mo_hinh_trung_url_du_phong_khong_gay_loi_trung(url: str) -> None:
    node = _plan_node("redis", "Tiêu đề", url)
    assert 2 <= len(node.resources) <= 5
    keys = [url_key(r["url"]) for r in node.resources]
    assert len(set(keys)) == len(keys)
    assert resource_list_problem(list(node.resources), DOMAINS) is None


def test_gh121_advisor_du_phong_khi_khong_co_nut_la_overview_cong_learn_mien_phi() -> None:
    node = _nodes(build_fallback_plan(_inp()))["redis"]
    assert list(node.resources) == [
        {"title": "Tổng quan về Redis", "url": "https://en.wikipedia.org/wiki/Special:Search?search=Redis",
         "kind": "overview", "cost": "free"},
        {"title": "Tài liệu học Redis trên roadmap.sh", "url": "https://roadmap.sh/search?q=Redis",
         "kind": "learn", "cost": "free"},
    ]  # fmt: skip


def test_gh121_advisor_tieu_de_mo_hinh_cat_o_120_ky_tu() -> None:
    node = _plan_node("redis", "T" * 400, "https://docs.python.org/3/redis")
    assert len(node.resources[-1]["title"]) == 120
    assert resource_list_problem(list(node.resources), DOMAINS) is None


def test_gh121_advisor_khong_con_doc_khoa_resource_cu() -> None:
    legacy = {**CURATED_GOOD, "resources": "x", "resource": {"title": "Cũ", "url": "https://git-scm.com/old"}}
    node = _nodes(build_fallback_plan(_inp(reference_nodes={"git": legacy})))["git"]
    assert all(r["title"] != "Cũ" for r in node.resources)
    assert node.resource_url != "https://git-scm.com/old"
