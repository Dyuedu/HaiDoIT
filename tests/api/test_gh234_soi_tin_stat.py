"""#234, #235, FR-28 — `posting-check` nguồn `stat`: số thật từ `stat_cells`, nhóm và cờ `have` do `build_match` đặt (#230)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from posting_samples import HAVE_16_OF_18, POSTING_SKILLS, csv
from sqlalchemy import Engine

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot
from tests.steps.conftest import S

RULES = load_rules()
URL = "/api/v1/posting-check"
SOURCES = ("city_shares", "skill_rates", "newcomer_roles", "learning_path", "skill_roles", "posting_check", "city_detail")


def _client(engine: Engine) -> TestClient:
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES)
    return TestClient(create_app(dict.fromkeys(SOURCES, stat)), raise_server_exceptions=False)


def _seed(engine: Engine) -> None:
    """Ô backend × junior: n 80, 60 tin quét. java 0.6 (core), sql 0.2 (common), git 0.05 (specific). Ô mọi cấp có java."""
    _snapshot(engine)
    _cell(engine, "backend", "junior", 80, 60, {"java": 36, "sql": 12, "git": 3})
    _cell(engine, "backend", "all", 500, 400, {"java": 200, "sql": 80, "git": 10})


def _get(client: TestClient, **extra: str) -> dict[str, Any]:
    params = {"role": "backend", "level": "junior", "skills": "java,sql,git,docker"} | extra
    resp = client.get(URL, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _by_code(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {s["skill"]["code"]: s for s in body["data"]["match"]["skills"]}


# ------------------------------------------------------------------ #234 AC1: đã có / còn thiếu


def test_gh234_ac1_ky_nang_da_luu_ma_tin_nhac_la_have_true_con_lai_false(pg_engine: Engine) -> None:
    _seed(pg_engine)
    by_code = _by_code(_get(_client(pg_engine), have="java,git,python"))
    assert {c: s["have"] for c, s in by_code.items()} == {"java": True, "sql": False, "git": True, "docker": False}


def test_gh234_ac1_khong_co_ho_so_thi_have_va_level_deu_null(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine))
    assert all(s["have"] is None for s in body["data"]["match"]["skills"])
    assert body["data"]["match"]["level"] is None and body["data"]["has_profile"] is False


# ------------------------------------------------------------------ #234 AC2: nhóm theo θ của snapshot


def test_gh234_ac2_nhom_core_common_specific_theo_theta_cua_snapshot(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), have="java")
    by_code = _by_code(body)
    assert [by_code[c]["group"] for c in ("java", "sql", "git")] == ["core", "common", "specific"]
    assert body["meta"]["thresholds"]["theta_version"] == "theta-1"
    assert body["data"]["match"]["status"] == "ready"


def test_gh234_ac2_ky_nang_cua_tin_khong_co_dong_trong_o_la_specific_ty_le_0(pg_engine: Engine) -> None:
    _seed(pg_engine)
    docker = _by_code(_get(_client(pg_engine), have="java"))["docker"]
    assert docker["group"] == "specific" and docker["rate"]["value"] == 0.0 and docker["rate"]["display"] == "shown"


def test_gh234_ac2_o_duoi_nguong_mau_la_not_enough_data_khong_nhom(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", 10, 8, {"java": 6, "sql": 2})
    _cell(pg_engine, "backend", "all", 20, 15, {"java": 9, "sql": 3})  # không ô nào đủ 30 tin
    body = _get(_client(pg_engine), have="java")
    match = body["data"]["match"]
    assert match["status"] == "not_enough_data" and match["groups"] == [] and match["level"] is None
    assert all(s["group"] is None and s["rate"]["display"] == "null_data" and s["rate"]["value"] is None for s in match["skills"])


# ------------------------------------------------------------------ #235: danh sách đặt đầu CV


def test_gh235_ac1_cv_first_la_dung_ky_nang_da_luu_va_tin_nhac_theo_thu_tu_skills(pg_engine: Engine) -> None:
    _seed(pg_engine)
    match = _get(_client(pg_engine), have="python,git,java,rest_api")["data"]["match"]
    assert match["cv_first"] == ["java", "git"]  # core trước specific; `python` và `rest_api` tin không nhắc
    assert match["cv_first"] == [s["skill"]["code"] for s in match["skills"] if s["have"]]


def test_gh235_ac1_khong_co_ho_so_thi_cv_first_rong(pg_engine: Engine) -> None:
    _seed(pg_engine)
    assert _get(_client(pg_engine))["data"]["match"]["cv_first"] == []


# ------------------------------------------------------------------ quay về, 404, meta


def test_gh234_cap_khong_co_o_quay_ve_o_moi_cap_kem_nhan(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), level="senior", have="java")
    data, meta = body["data"], body["meta"]
    assert data["cell_id"] == "vn.backend" and data["level"] == "senior"
    label = meta["cells"]["vn.backend"]["fallback_label"]
    assert label and "Backend" in label and "mọi cấp" in label
    assert _by_code(body)["java"]["rate"]["cell_id"] == "vn.backend"


def test_gh234_o_cap_co_n_bang_0_quay_ve_o_moi_cap_voi_nhan_cua_posting_check(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _cell(pg_engine, "backend", "senior", 0, 0, {})
    body = _get(_client(pg_engine), level="senior", have="java")
    assert body["data"]["cell_id"] == "vn.backend"
    assert body["meta"]["cells"]["vn.backend"]["fallback_label"]


def test_gh234_cap_unknown_cung_quay_ve_o_moi_cap(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), level="unknown")
    assert body["data"]["cell_id"] == "vn.backend"
    assert body["meta"]["cells"]["vn.backend"]["fallback_label"]


def test_gh234_vai_tro_khong_co_o_nao_la_404_unknown_cell_khong_phai_500(pg_engine: Engine) -> None:
    _seed(pg_engine)
    client = _client(pg_engine)
    for role in ("data_engineer", "khong_ton_tai"):
        resp = client.get(URL, params={"role": role, "level": "junior", "skills": "java"})
        assert resp.status_code == 404, (role, resp.text)
        assert resp.json()["error"]["code"] == "unknown_cell"


def test_gh234_meta_co_ngay_snapshot_theta_va_n_cua_o(pg_engine: Engine) -> None:
    _seed(pg_engine)
    meta = _get(_client(pg_engine))["meta"]
    assert meta["snapshot_date"] == S
    assert meta["thresholds"]["theta_version"] == "theta-1" and meta["thresholds"]["min_sample"] == 30
    assert meta["cells"]["vn.backend.junior"]["n"] == 80
    assert meta["cells"]["vn.backend.junior"]["fallback_label"] is None
    assert sorted(meta["sources"]) == ["itviec", "zalo"]


def test_gh234_market_va_warnings_van_not_ready(pg_engine: Engine) -> None:
    _seed(pg_engine)
    data = _get(_client(pg_engine))["data"]
    assert data["market"]["status"] == "not_ready" and data["warnings"]["status"] == "not_ready"


# ------------------------------------------------------------------ cùng đáp án với bản giả


def test_gh234_ban_that_va_ban_gia_cho_cung_match_khi_cung_ty_le(pg_engine: Engine) -> None:
    fake = FakeMarket()
    fake_rates = fake.skill_rates(role="backend", level="junior")
    rates = fake_rates.data
    n = fake_rates.meta.cells["vn.backend.junior"].n
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", n, n, {r.skill: round(r.rate.value * n) for r in rates.rows if r.rate.value is not None})
    skills, have = POSTING_SKILLS, HAVE_16_OF_18
    stat = _get(_client(pg_engine), skills=csv(skills), have=csv(have))["data"]["match"]
    fake_match = fake.posting_check(
        role="backend", level="junior", have=have, skills=skills, facts=__import__("haido_api.schemas.posting", fromlist=["PostingFacts"]).PostingFacts()
    ).data.match.model_dump(mode="json")

    def shape(m: dict[str, Any]) -> Any:
        rows = [(s["skill"]["code"], s["group"], s["have"]) for s in m["skills"]]
        return m["status"], rows, m["groups"], m["level"], m["cv_first"], m["config_version"]

    assert shape(stat) == shape(fake_match)


def test_gh234_ban_that_dung_chung_build_match_voi_ban_gia() -> None:
    import haido_api.fake_market as fm
    import haido_api.stat_market as sm

    assert sm.build_match is fm.build_match


@pytest.mark.parametrize("weights", [{"core": 3, "common": 2, "specific": 1}])
def test_fr28_ban_that_lay_trong_so_va_phien_ban_tu_cau_hinh(pg_engine: Engine, weights: dict[str, int]) -> None:
    assert dict(RULES.posting_match_weights) == weights
    _seed(pg_engine)
    match = _get(_client(pg_engine), have="java")["data"]["match"]
    assert match["config_version"] == RULES.config_version
    assert match["level"] == {"points": 3, "max_points": 7, "percent": 43}  # java 3 / (3 + 2 + 1 + 1)


# ------------------------------------------------------------------ Review #234 (2026-12-05)


def test_gh234_review_ky_nang_duoi_theta_common_hien_ty_le_that_khong_phai_0(pg_engine: Engine) -> None:
    """git 3/60 = 0.05 < θ_common: `skill_rates` không có dòng, nhưng soi tin phải hiện 0.05 (nhóm specific), không 0."""
    _seed(pg_engine)
    by_code = _by_code(_get(_client(pg_engine), have="java"))
    assert by_code["git"]["group"] == "specific"
    assert by_code["git"]["rate"]["value"] == pytest.approx(0.05)
    assert by_code["git"]["rate"]["display"] == "shown"
    assert by_code["docker"]["rate"]["value"] == 0.0  # không có dòng nào trong ô: 0


def test_gh234_review_quay_ve_dung_nhan_va_o_cua_skill_rates(pg_engine: Engine) -> None:
    """Cấp không có ô: soi tin dùng đúng ô và nhãn quay về của `skill-rates` (cùng màn hồ sơ kỹ năng), không nhãn riêng."""
    _seed(pg_engine)
    client = _client(pg_engine)
    check = _get(client, level="senior")
    rates = client.get("/api/v1/skill-rates", params={"role": "backend", "level": "senior"})
    assert rates.status_code == 200, rates.text
    assert check["data"]["cell_id"] == rates.json()["data"]["cell_id"]
    assert check["meta"]["cells"] == rates.json()["meta"]["cells"]
