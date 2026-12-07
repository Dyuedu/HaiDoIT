"""FR-22, FR-24 — nội dung lộ trình tự kiểm lúc nạp, không còn bước giảng viên rà soát (DEC-14, #371)."""

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_api.stat_path import PATH_FILE, RolePath, load_paths
from haido_core.config import load_rules
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot

RAW = json.loads(PATH_FILE.read_text(encoding="utf-8"))


def _raw() -> dict[str, Any]:
    return copy.deepcopy(RAW)


def _load(tmp_path: Path, raw: dict[str, Any]) -> dict[str, RolePath]:
    file = tmp_path / "p.json"
    file.write_text(json.dumps(raw), encoding="utf-8")
    return load_paths(file)


def test_gh371_noi_dung_that_nap_duoc_giu_vai_tro_c1_va_moi_vai_tro_nam_trong_rules() -> None:
    roles = set(load_paths())
    assert {"backend", "data_engineer"} <= roles
    assert roles <= set(load_rules().roles)
    assert all("review" not in entry for entry in RAW["roles"].values())


def test_gh371_vai_tro_chi_co_skills_va_topics_nap_duoc(tmp_path: Path) -> None:
    raw = _raw()
    for entry in raw["roles"].values():
        entry.pop("review", None)
        assert set(entry) == {"skills", "topics"}
    paths = _load(tmp_path, raw)
    assert set(paths) == set(raw["roles"]) and paths["backend"].nodes
    assert set(raw) == {"_note", "resource_domains", "roles"}  # #121: thêm resource_domains


def test_gh371_review_con_sot_la_loi_nam_ten_vai_tro(tmp_path: Path) -> None:
    for value in (None, {"reviewed_on": "2026-12-01", "record": "docs/x.md"}):
        raw = _raw()
        raw["roles"]["backend"]["review"] = value
        with pytest.raises(ValueError, match="backend"):
            _load(tmp_path, raw)


def test_gh371_khoa_la_cua_vai_tro_la_loi(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["data_engineer"]["owner"] = "ai đó"
    with pytest.raises(ValueError, match="data_engineer"):
        _load(tmp_path, raw)


@pytest.mark.parametrize("code", ["Khong Co", "khong_co_ma_nay"])
def test_gh371_ma_ky_nang_la_la_loi(tmp_path: Path, code: str) -> None:
    # `khong_co_ma_nay` đúng định dạng nhưng không có trong từ vựng: phải bị từ chối
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["skill"] = code
    with pytest.raises(ValueError, match=rf"backend.*{code}"):
        _load(tmp_path, raw)


@pytest.mark.parametrize("blurb", ["", "   ", None, 5])
def test_gh371_blurb_rong_la_loi(tmp_path: Path, blurb: object) -> None:
    raw = _raw()
    node = raw["roles"]["backend"]["skills"][0]
    node["blurb"] = blurb
    with pytest.raises(ValueError, match=rf"backend.*{node['skill']}"):
        _load(tmp_path, raw)


@pytest.mark.parametrize("url", ["http://example.com/a", "", "ftp://x.vn", None, "https://", "https:// "])
def test_gh371_url_khong_phai_https_la_loi(tmp_path: Path, url: object) -> None:
    raw = _raw()
    node = raw["roles"]["backend"]["skills"][0]
    node["resources"][0]["url"] = url
    with pytest.raises(ValueError, match=rf"backend.*{node['skill']}"):
        _load(tmp_path, raw)


@pytest.mark.parametrize("item", [{"url": "https://example.com"}, {"title": " ", "url": "https://example.com"}, None])
def test_gh371_tai_lieu_thieu_tieu_de_la_loi(tmp_path: Path, item: object) -> None:
    raw = _raw()
    node = raw["roles"]["backend"]["skills"][0]
    node["resources"][0] = item
    with pytest.raises(ValueError, match=rf"backend.*{node['skill']}"):
        _load(tmp_path, raw)


def test_gh371_ky_nang_trong_chu_de_khong_co_nut_la_loi(tmp_path: Path) -> None:
    raw = _raw()
    in_topic = {code for topic in raw["roles"]["backend"]["topics"] for code in topic["skills"]}
    skills = raw["roles"]["backend"]["skills"]
    removed = skills.pop(next(i for i, node in enumerate(skills) if node["skill"] in in_topic))
    for node in skills:
        node["requires"] = [r for r in node["requires"] if r != removed["skill"]]
    with pytest.raises(ValueError, match=rf"backend.*{removed['skill']}.*không có nút"):
        _load(tmp_path, raw)


def _mutate_role(tmp_path: Path, role: str, change: Callable[[dict[str, Any]], None], match: str) -> None:
    raw = _raw()
    change(raw["roles"][role])
    with pytest.raises(ValueError, match=match):
        _load(tmp_path, raw)


def _first_node(entry: dict[str, Any]) -> dict[str, Any]:
    return entry["skills"][0]


@pytest.mark.parametrize("top", [[], "x", None, {"roles": []}, {"roles": "x"}, {"roles": {"backend": []}}, {"roles": {"backend": {"skills": {}, "topics": []}}}, {"roles": {"backend": {"skills": [], "topics": "x"}}}])
def test_gh371_hinh_dang_ngoai_la_value_error_khong_phai_key_hay_type_error(tmp_path: Path, top: object) -> None:
    with pytest.raises(ValueError):
        _load(tmp_path, top)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("name", "change"),
    [
        ("node không là object", lambda e: e["skills"].__setitem__(0, "x")),
        ("node thiếu skill", lambda e: _first_node(e).pop("skill")),
        ("node thiếu requires", lambda e: _first_node(e).pop("requires")),
        ("requires không là list", lambda e: _first_node(e).__setitem__("requires", "java")),
        ("requires có phần tử không phải chuỗi", lambda e: _first_node(e).__setitem__("requires", [1])),
        ("node thiếu foundation", lambda e: _first_node(e).pop("foundation")),
        ("foundation không là bool", lambda e: _first_node(e).__setitem__("foundation", "yes")),
        ("node thiếu blurb", lambda e: _first_node(e).pop("blurb")),
        ("node thiếu resources", lambda e: _first_node(e).pop("resources")),
        ("topic không là object", lambda e: e["topics"].__setitem__(0, "x")),
        ("topic thiếu title", lambda e: e["topics"][0].pop("title")),
        ("topic title rỗng", lambda e: e["topics"][0].__setitem__("title", " ")),
        ("topic thiếu choose_one", lambda e: e["topics"][0].pop("choose_one")),
        ("topic choose_one không là bool", lambda e: e["topics"][0].__setitem__("choose_one", 1)),
        ("topic skills không là list", lambda e: e["topics"][0].__setitem__("skills", "java")),
        ("topic skills có phần tử không phải chuỗi", lambda e: e["topics"][0].__setitem__("skills", [3])),
    ],
)
def test_gh371_hinh_dang_node_va_chu_de_sai_la_value_error_nam_ten_vai_tro(tmp_path: Path, name: str, change: Callable[[dict[str, Any]], None]) -> None:
    _mutate_role(tmp_path, "backend", change, "backend")


def test_gh371_trung_ma_ky_nang_trong_vai_tro_la_loi(tmp_path: Path) -> None:
    def change(entry: dict[str, Any]) -> None:
        entry["skills"].append(copy.deepcopy(_first_node(entry)))

    code = RAW["roles"]["backend"]["skills"][0]["skill"]
    _mutate_role(tmp_path, "backend", change, rf"backend.*{code}")


def test_gh371_ky_nang_o_hai_chu_de_la_loi_nam_ten_vai_tro(tmp_path: Path) -> None:
    def change(entry: dict[str, Any]) -> None:
        entry["topics"][1]["skills"].append(entry["topics"][0]["skills"][0])

    code = RAW["roles"]["backend"]["topics"][0]["skills"][0]
    _mutate_role(tmp_path, "backend", change, rf"backend.*{code}")


def test_gh371_requires_tro_toi_ma_khong_co_nut_la_loi_nam_ten_vai_tro(tmp_path: Path) -> None:
    def change(entry: dict[str, Any]) -> None:
        _first_node(entry)["requires"].append("python_khong_co_nut")

    _mutate_role(tmp_path, "data_engineer", change, "data_engineer.*python_khong_co_nut")


def _client(engine: Engine, paths: dict[str, RolePath]) -> TestClient:
    fake = FakeMarket()
    stat = StatMarket(engine_factory=lambda: engine, rules=load_rules(), paths=paths)
    app = create_app(
        {"city_shares": fake, "skill_rates": stat, "newcomer_roles": fake, "learning_path": stat, "skill_roles": fake, "posting_check": fake, "city_detail": fake}
    )
    return TestClient(app, raise_server_exceptions=False)


def test_gh371_vai_tro_trong_file_la_ready_khong_nhan_dau_nhap_va_vai_tro_vang_van_not_ready(pg_engine: Engine) -> None:
    paths = load_paths()
    _snapshot(pg_engine)
    for role in paths:
        _cell(pg_engine, role, "entry", 80, 60, dict.fromkeys(paths[role].nodes, 30))
    _cell(pg_engine, "other", "entry", 16, 16, {"html": 12})
    client = _client(pg_engine, paths)
    for role in paths:
        body = client.get("/api/v1/learning-path", params={"role": role, "level": "entry"}).json()
        assert body["data"]["status"] == "ready", role
        assert "draft_path" not in {n["code"] for n in body["meta"]["coverage_notes"]}, role
    body = client.get("/api/v1/learning-path", params={"role": "other", "level": "entry"}).json()
    assert body["data"]["status"] == "not_ready"
