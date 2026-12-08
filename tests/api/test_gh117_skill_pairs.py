"""AD-17, AD-22 — `GET /api/v1/skill-pairs` bản giả (#184, #117).

Thứ tự theo số cụm giảm dần rồi mã; tối đa 10 cặp; lọc theo kỹ năng thì kỹ năng đó luôn đứng đầu cặp; dưới ngưỡng thì `not_enough_data`.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.routes.market import SOURCE_ENV
from haido_core.config import load_rules

PATH = "/api/v1/skill-pairs"
RULES = load_rules()
RAW = json.loads((Path(__file__).resolve().parents[2] / "haido_api" / "fixtures" / "fake_market.json").read_text(encoding="utf-8"))
FIXTURE = RAW["skill_pairs"]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV}))


def _get(client: TestClient, **params: str) -> dict:
    resp = client.get(PATH, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _codes(body: dict) -> list[tuple[str, str]]:
    return [(p["skills"][0]["code"], p["skills"][1]["code"]) for p in body["data"]["pairs"]]


def test_ad17_gh117_fixture_co_du_va_chi_du_vai_tro_cua_config() -> None:
    assert set(FIXTURE) == set(RULES.roles)
    assert len(FIXTURE["backend"]) >= 12  # để giới hạn 10 có tác dụng
    for pairs in FIXTURE.values():
        assert all(a < b for a, b in (p["skills"] for p in pairs))


def test_ad17_gh117_ac1_vai_tro_du_mau_tra_toi_da_10_cap_theo_so_cum_giam_dan(client: TestClient) -> None:
    body = _get(client, role="backend")
    data = body["data"]
    assert data["status"] == "ok" and data["cell_id"] == "vn.backend.entry" and data["level"] == "entry"
    assert data["skill"] is None and len(data["pairs"]) == 10
    keys = [(-p["count"], p["skills"][0]["code"], p["skills"][1]["code"]) for p in data["pairs"]]
    assert keys == sorted(keys)
    top = max(FIXTURE["backend"], key=lambda p: p["count"])
    assert data["pairs"][0]["count"] == top["count"]


def test_ad17_gh117_hoa_so_cum_xep_theo_ma_ky_nang_tang_dan(client: TestClient) -> None:
    counts = [p["count"] for p in _get(client, role="backend")["data"]["pairs"]]
    assert len(counts) != len(set(counts)), "bản giả cần ít nhất hai cặp cùng số cụm để thử luật hòa"


def test_ad17_gh117_share_la_stat_pair_share_bang_count_chia_n(client: TestClient) -> None:
    body = _get(client, role="backend")
    data = body["data"]
    cell = body["meta"]["cells"][data["cell_id"]]
    assert data["n"] == cell["n_by_measure"]["skill_count"] and data["n_entry"] == cell["n"]
    assert data["n"] >= body["meta"]["thresholds"]["min_sample"]
    for pair in data["pairs"]:
        share = pair["share"]
        assert share["kind"] == "pair_share" and share["display"] == "shown" and share["cell_id"] == data["cell_id"]
        assert share["value"] == pair["count"] / data["n"]
        assert pair["skills"][0]["name"] and pair["skills"][1]["name"]


def test_ad17_gh117_ac3_loc_theo_ky_nang_chi_cap_co_ky_nang_do_va_no_dung_dau(client: TestClient) -> None:
    body = _get(client, role="backend", skill="sql")
    data = body["data"]
    assert data["skill"] == {"code": "sql", "name": "SQL"}
    assert data["pairs"]
    assert all(p["skills"][0]["code"] == "sql" for p in data["pairs"])
    stored = {frozenset(p["skills"]): p["count"] for p in FIXTURE["backend"] if "sql" in p["skills"]}
    assert {frozenset(c["code"] for c in p["skills"]): p["count"] for p in data["pairs"]} == stored
    keys = [(-p["count"], p["skills"][1]["code"]) for p in data["pairs"]]
    assert keys == sorted(keys)


def test_ad17_gh117_loc_van_gioi_han_10_cap(client: TestClient) -> None:
    stored = [p for p in FIXTURE["backend"] if "java" in p["skills"]]
    assert len(stored) > 10, "bản giả cần hơn 10 cặp của java để giới hạn có tác dụng khi lọc"
    assert len(_get(client, role="backend", skill="java")["data"]["pairs"]) == 10


def test_ad17_gh117_ky_nang_khong_dong_cap_nao_la_ok_va_rong(client: TestClient) -> None:
    data = _get(client, role="backend", skill="python")["data"]  # có trong từ vựng, bản giả không có cặp nào của nó ở backend
    assert data["status"] == "ok" and data["pairs"] == [] and data["skill"]["code"] == "python"


def test_ad17_gh117_ac2_duoi_ngung_not_enough_data_co_n_va_khong_co_cap(client: TestClient) -> None:
    body = _get(client, role="game")  # n = 43 nhưng skill_count = 12
    data, meta = body["data"], body["meta"]
    assert data["status"] == "not_enough_data" and data["pairs"] == []
    assert data["n"] == 12 < meta["thresholds"]["min_sample"] and data["n_entry"] == 43
    cell = meta["cells"][data["cell_id"]]
    assert cell["n_by_measure"]["skill_count"] == 12 and cell["insufficient_by_measure"]["skill_count"] is True
    assert _get(client, role="game", skill="python")["data"]["pairs"] == []


def test_ad17_gh117_dung_nguong_30_van_du_mau_va_ok_rong_khi_khong_cap(client: TestClient) -> None:
    mobile = _get(client, role="mobile")["data"]
    assert mobile["status"] == "ok" and mobile["n"] == RULES.min_sample
    empty = [r for r, pairs in FIXTURE.items() if not pairs and RAW["cells"][f"vn.{r}.entry"]["n_by_measure"]["skill_count"] >= RULES.min_sample]
    assert empty, "bản giả cần một vai trò đủ mẫu mà không có cặp nào"
    data = _get(client, role=empty[0])["data"]
    assert data["status"] == "ok" and data["pairs"] == []


def test_ad17_gh117_ky_nang_la_404_unknown_skill_vai_tro_sai_422(client: TestClient) -> None:
    resp = client.get(PATH, params={"role": "backend", "skill": "khong_co_ky_nang_nay"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_skill"
    assert client.get(PATH, params={"role": "khong_co_vai_tro"}).status_code == 422
    assert client.get(PATH).status_code == 422
    assert client.get(PATH, params={"role": "all"}).status_code == 422  # `all` không phải vai trò
    assert client.get(PATH, params={"role": "backend", "skill": "SQL!"}).status_code == 422


def test_ad17_gh117_nguon_dung_bien_skill_rates() -> None:
    assert SOURCE_ENV["skill_rates"] == "HAIDO_MARKET_SOURCE_SKILL_RATES"


def test_ad17_gh117_moi_vai_tro_cua_fixture_tra_200_va_dung_hop_dong_envelope(client: TestClient) -> None:
    for role in RULES.roles:
        body = _get(client, role=role)
        assert body["data"]["cell_id"] == f"vn.{role}.entry"
        assert len(body["data"]["pairs"]) <= 10
