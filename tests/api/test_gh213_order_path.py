"""#213 (FR-22, AD-2) — thứ tự kỹ năng của lộ trình chỉ do phép 8 (`order_path`) quyết, từ đồ thị trong file nội dung và θ đóng băng.

Chặng là chủ đề (1-based); nhóm lấy từ snapshot (đã so với θ của snapshot, #102); tỷ lệ là giá trị Stat (ẩn là 0);
cạnh là `requires`. `build_stages` không có khóa xếp riêng.
"""

import json
import os
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

import haido_api.schemas.learning_path as schema
from haido_api import advisor_service, learning_path
from haido_api.fake_market import FakeMarket
from haido_api.learning_path import PathGraphError, Topic, build_stages
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import Stat
from haido_core.domain.path_order import PathOrderer, PathOrderError
from haido_core.domain.registry import GraphEdge, PathRequest, PathSkill, SkillBand
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot
from tests.api.test_fr22_learning_path_stat import ALL_BACKEND, CONTENT
from tests.api.test_gh102_stat_market_theta import CURRENT_TEST, WITH_TEST, _set_version

ROOT = Path(__file__).resolve().parents[2]
CELL = "vn.backend.entry"


def _stat(value: float | None) -> Stat:
    return Stat(
        value=value,
        kind=MeasureKind.SKILL_RATE,
        display=DisplayState.NULL_DATA if value is None else DisplayState.SHOWN,
        cell_id=CELL,
    )


def _node(requires: list[str]) -> dict[str, Any]:
    return {"requires": requires, "foundation": False, "blurb": "x", "resources": [{"title": "t", "url": "https://x.test", "kind": "learn", "cost": "free"}, {"title": "u", "url": "https://x.test/2", "kind": "practice", "cost": "free"}]}


def _build(
    topics: list[Topic], requires: dict[str, list[str]], groups: dict[str, str | None], rates: dict[str, float | None]
) -> list[list[str]]:
    nodes = {code: _node(needs) for code, needs in requires.items()}
    stats = {code: _stat(rates[code]) for code in nodes}
    return [[s.skill for s in st.skills] for st in build_stages(topics, nodes, stats, groups)]


def _op8(
    topics: list[Topic], requires: dict[str, list[str]], groups: dict[str, str | None], rates: dict[str, float | None]
) -> list[str]:
    """Phép 8 gọi trực tiếp với cùng nút, cạnh, nhóm, tỷ lệ."""
    stage = {c: n for n, t in enumerate(topics, 1) for c in t.skills}
    skills = tuple(PathSkill(c, stage[c], BAND[groups[c]], rates[c] or 0.0) for c in requires)
    edges = tuple(GraphEdge(n, c) for c, needs in requires.items() for n in needs)
    return list(PathOrderer().order_path(PathRequest(tuple(requires), edges, skills)))


def _split(flat: list[str], topics: list[Topic]) -> list[list[str]]:
    return [[c for c in flat if c in t.skills] for t in topics]


BAND = {"core": SkillBand.CORE, "common": SkillBand.COMMON, "company_specific": SkillBand.RARE, None: SkillBand.RARE}
TOPICS = [Topic("A", False, ("a1", "a2", "a3", "a4")), Topic("B", False, ("b1", "b2", "b3"))]
REQUIRES = {"a1": [], "a2": [], "a3": [], "a4": [], "b1": ["a3"], "b2": ["a1", "a4"], "b3": []}
GROUPS: dict[str, str | None] = {
    "a1": "common", "a2": "core", "a3": "company_specific", "a4": "common", "b1": "core", "b2": "common", "b3": "core",
}  # fmt: skip
RATES: dict[str, float | None] = {"a1": 0.3, "a2": 0.5, "a3": 0.4, "a4": 0.3, "b1": 0.9, "b2": 0.2, "b3": 0.4}


# ---------------------------------------------------------------- AC 1: thứ tự đến từ đồ thị và θ


def test_gh213_ac1_thu_tu_trong_chang_bang_dau_ra_cua_order_path() -> None:
    got = _build(TOPICS, REQUIRES, GROUPS, RATES)
    assert got == _split(_op8(TOPICS, REQUIRES, GROUPS, RATES), TOPICS)
    assert got == [["a2", "a1", "a4", "a3"], ["b1", "b3", "b2"]]  # nhóm, tỷ lệ giảm dần, mã A-Z (a1, a4 hòa tỷ lệ)


def test_gh213_ac1_doi_nhom_do_theta_doi_thu_tu() -> None:
    """θ đóng băng của snapshot quyết `group`; cùng tỷ lệ, nhóm khác thì thứ tự khác."""
    rates: dict[str, float | None] = {"a1": 0.3, "a2": 0.2, "a3": 0.1, "a4": 0.05, "b1": 0.3, "b2": 0.2, "b3": 0.1}
    low: dict[str, str | None] = dict.fromkeys(REQUIRES, "common")
    high = low | {"a2": "core", "a4": "core"}
    assert _build(TOPICS, REQUIRES, low, rates)[0] == ["a1", "a2", "a3", "a4"]
    assert _build(TOPICS, REQUIRES, high, rates)[0] == ["a2", "a4", "a1", "a3"]
    assert _build(TOPICS, REQUIRES, high, rates) == _split(_op8(TOPICS, REQUIRES, high, rates), TOPICS)


def test_gh213_ac1_canh_thang_nhom_va_ty_le() -> None:
    """b1 là cốt lõi 0.9 còn a3 là riêng công ty 0.4, nhưng b1 cần a3: a3 đứng trước b1."""
    flat = [c for st in _build(TOPICS, REQUIRES, GROUPS, RATES) for c in st]
    assert flat.index("a3") < flat.index("b1")
    assert flat.index("a1") < flat.index("b2") and flat.index("a4") < flat.index("b2")


def test_gh213_ac1_nhom_an_va_rieng_cong_ty_la_rare_ty_le_an_la_0() -> None:
    assert [schema.band_of(g) for g in ("core", "common", "company_specific", None)] == [
        SkillBand.CORE, SkillBand.COMMON, SkillBand.RARE, SkillBand.RARE,
    ]  # fmt: skip
    hidden = dict.fromkeys(REQUIRES, None)
    assert _build(TOPICS, REQUIRES, hidden, dict.fromkeys(REQUIRES)) == [["a1", "a2", "a3", "a4"], ["b1", "b2", "b3"]]


def test_gh213_ac1_khong_con_khoa_xep_rieng() -> None:
    for module in (learning_path, schema, advisor_service):
        assert not hasattr(module, "order_key"), module.__name__


def test_gh213_ac1_phep_8_xep_chu_de_sau_chu_de_dung_sau_thi_bao_loi(monkeypatch: pytest.MonkeyPatch) -> None:
    real = PathOrderer.order_path
    monkeypatch.setattr(PathOrderer, "order_path", lambda self, req: tuple(reversed(real(self, req))))
    with pytest.raises(PathGraphError, match="chủ đề"):
        _build(TOPICS, REQUIRES, GROUPS, RATES)


def test_gh213_ac1_phep_8_tu_choi_thi_ra_path_graph_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(self: PathOrderer, req: PathRequest) -> tuple[str, ...]:
        raise PathOrderError("vòng")

    monkeypatch.setattr(PathOrderer, "order_path", refuse)
    with pytest.raises(PathGraphError, match="Phép 8"):
        _build(TOPICS, REQUIRES, GROUPS, RATES)


def test_gh213_ac1_api_thu_tu_trong_chang_bang_order_path_theo_theta(pg_engine: Engine) -> None:
    """Hai θ đóng băng khác nhau cho nhóm khác nhau; ở mỗi θ, thứ tự response bằng đầu ra của `order_path`."""
    _snapshot(pg_engine)
    rates = dict.fromkeys(ALL_BACKEND, 12) | {"java": 31, "python": 24, "javascript": 21, "csharp": 12}
    _cell(pg_engine, "backend", "entry", 80, 60, rates)
    _cell(pg_engine, "backend", "all", 500, 400, dict.fromkeys(ALL_BACKEND, 200))
    seen = {}
    for version in ("theta-1", "theta-test"):
        _set_version(pg_engine, version)
        stat = StatMarket(engine_factory=lambda: pg_engine, rules=WITH_TEST, paths=CONTENT)
        fake = FakeMarket()
        app = create_app(
            {"city_shares": fake, "skill_rates": stat, "newcomer_roles": fake, "learning_path": stat, "skill_roles": fake, "posting_check": fake, "city_detail": fake}
        )
        resp = TestClient(app, raise_server_exceptions=False).get("/api/v1/learning-path", params={"role": "backend", "level": "entry"})
        assert resp.status_code == 200, resp.text
        stages = resp.json()["data"]["stages"]
        flat = [s for st in stages for s in st["skills"]]
        seen[version] = {s["skill"]: s["group"] for s in flat}
        topics = [Topic(st["title"], st["choose_one"], tuple(s["skill"] for s in st["skills"])) for st in stages]
        expected = _op8(
            topics,
            {s["skill"]: CONTENT["backend"].nodes[s["skill"]]["requires"] for s in flat},
            {s["skill"]: s["group"] for s in flat},
            {s["skill"]: s["rate"]["value"] for s in flat},
        )
        assert [[s["skill"] for s in st["skills"]] for st in stages] == _split(expected, topics)
    assert seen["theta-1"] != seen["theta-test"], "θ khác phải cho nhóm khác"
    assert CURRENT_TEST.theta_version == "theta-test"


# ---------------------------------------------------------------- AC 2: cùng đồ thị, cùng θ, cùng thứ tự


def test_gh213_ac2_xao_thu_tu_dau_vao_van_ra_cung_thu_tu() -> None:
    expected = _build(TOPICS, REQUIRES, GROUPS, RATES)
    rng = random.Random(213)
    for _ in range(20):
        codes = list(REQUIRES)
        rng.shuffle(codes)
        shuffled = {c: rng.sample(REQUIRES[c], len(REQUIRES[c])) for c in codes}
        topics = [Topic(t.title, t.choose_one, tuple(rng.sample(t.skills, len(t.skills)))) for t in TOPICS]
        assert _build(topics, shuffled, GROUPS, RATES) == expected


_SCRIPT = """
import json, zlib
from haido_api.learning_path import build_stages
from haido_api.stat_path import load_paths
from haido_core.domain.envelope import Stat
from haido_core.domain.display_policy import DisplayState, MeasureKind
p = load_paths()["backend"]
rate = {c: (zlib.crc32(c.encode()) % 10) / 10 for c in p.nodes}
stats = {c: Stat(value=rate[c], kind=MeasureKind.SKILL_RATE, display=DisplayState.SHOWN, cell_id="x") for c in p.nodes}
groups = {c: ("core", "common")[zlib.crc32(c.encode()) % 2] for c in p.nodes}
print(json.dumps([[s.skill for s in st.skills] for st in build_stages(p.topics, p.nodes, stats, groups)]))
"""


@pytest.mark.determinism
def test_gh213_ac2_hai_hash_seed_cung_thu_tu() -> None:
    outs = []
    for seed in ("0", "1"):
        env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONUTF8": "1"}
        run = subprocess.run([sys.executable, "-c", _SCRIPT], check=False, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        assert run.returncode == 0, run.stderr[-300:]
        outs.append(json.loads(run.stdout))
    assert outs[0] == outs[1] and len(outs[0]) > 3
