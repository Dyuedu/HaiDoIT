"""AD-17, AD-22 — `GET /api/v1/language-shares` bản giả (#175, #115).

Mỗi ngôn ngữ có ba phần (bắt buộc, điểm cộng, không nhắc) cộng đúng 1,0; dưới ngưỡng mẫu thì `not_enough_data` và không có tỷ trọng.
"""

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.routes.market import SOURCE_ENV
from haido_core.config import load_rules
from haido_core.domain.language_shares import apportion_percent, share_values

PATH = "/api/v1/language-shares"
RULES = load_rules()
RAW = json.loads((Path(__file__).resolve().parents[2] / "haido_api" / "fixtures" / "fake_market.json").read_text(encoding="utf-8"))
FIXTURE = RAW["language_shares"]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV}))


def _get(client: TestClient, role: str) -> dict:
    resp = client.get(PATH, params={"role": role})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_gh175_fixture_co_du_va_chi_du_vai_tro_cua_config() -> None:
    assert set(FIXTURE) == set(RULES.roles)


def test_ad17_gh175_ba_ty_trong_cua_moi_ngon_ngu_cong_dung_1_0(client: TestClient) -> None:
    """AC1 của #115 và AC1 của #175: bắt buộc + điểm cộng + không nhắc = 100%."""
    checked = 0
    for role in RULES.roles:
        body = _get(client, role)
        if body["data"]["status"] != "ok":
            continue
        for lang in body["data"]["languages"]:
            shares = [lang[k]["share"]["value"] for k in ("required", "plus", "absent")]
            assert math.fsum(shares) == 1.0, (role, lang["language"], shares)
            counts = [lang[k]["count"] for k in ("required", "plus", "absent")]
            assert sum(counts) == body["data"]["n"]
            checked += 1
    assert checked >= 20  # nhiều vai trò đủ mẫu, mỗi vai trò hai ngôn ngữ


def test_ad17_gh175_ty_trong_do_may_chu_tinh_khop_cach_chia_xac_dinh(client: TestClient) -> None:
    body = _get(client, "backend")["data"]
    for lang in body["languages"]:
        counts = tuple(lang[k]["count"] for k in ("required", "plus", "absent"))
        assert tuple(lang[k]["share"]["value"] for k in ("required", "plus", "absent")) == share_values(apportion_percent(counts))


def test_ad17_gh175_tin_diem_cong_nam_o_diem_cong_khong_nam_o_bat_buoc(client: TestClient) -> None:
    """AC2 của #115: bản giả có tin nêu tiếng Nhật là điểm cộng; số đó nằm ở `plus`, không cộng vào `required`."""
    backend = _get(client, "backend")["data"]
    ja = next(lang for lang in backend["languages"] if lang["language"] == "japanese")
    raw = FIXTURE["backend"]["japanese"]
    assert (ja["required"]["count"], ja["plus"]["count"]) == (raw["required"], raw["plus"])
    assert ja["plus"]["count"] > 0


def test_ad17_gh175_duoi_nguong_tra_not_enough_data_co_n_va_khong_co_ty_trong(client: TestClient) -> None:
    """AC3 của #115 và AC2 của #178: dưới `min_sample` thì không có phần trăm nào."""
    body = _get(client, "frontend")
    data, meta = body["data"], body["meta"]
    assert data["status"] == "not_enough_data"
    assert data["n"] == FIXTURE["frontend"]["scanned"] < meta["thresholds"]["min_sample"]
    assert data["languages"] == []
    cell = meta["cells"][data["cell_id"]]
    assert cell["n_by_measure"]["language_scanned"] == data["n"]
    assert cell["insufficient_by_measure"]["language_scanned"] is True


def test_ad17_gh175_dung_nguong_30_van_du_mau(client: TestClient) -> None:
    ok = [r for r, v in FIXTURE.items() if v["scanned"] == RULES.min_sample]
    assert ok, "bản giả cần một vai trò đúng 30 tin đã quét"
    assert _get(client, ok[0])["data"]["status"] == "ok"
    assert _get(client, "devops")["data"]["n"] == 0  # 0 tin: không đủ dữ liệu, không chia cho 0
    assert _get(client, "devops")["data"]["status"] == "not_enough_data"


def test_ad17_gh175_meta_co_n_nguon_va_snapshot(client: TestClient) -> None:
    body = _get(client, "backend")
    meta = body["meta"]
    assert meta["snapshot_date"] and meta["sources"] and meta["snapshot_status"] in ("published", "partial")
    assert meta["thresholds"]["min_sample"] == RULES.min_sample
    cell = meta["cells"][body["data"]["cell_id"]]
    assert cell["n"] >= body["data"]["n"]
    assert body["data"]["level"] == "entry"
    assert body["data"]["cell_id"] == "vn.backend.entry"


def test_ad17_gh175_moi_phan_tram_la_stat_cung_o_va_display_theo_cho_mau(client: TestClient) -> None:
    body = _get(client, "backend")["data"]
    for lang in body["languages"]:
        for key in ("required", "plus", "absent"):
            stat = lang[key]["share"]
            assert stat["kind"] == "language_share" and stat["display"] == "shown"
            assert stat["cell_id"] == body["cell_id"]


def test_gh175_vai_tro_la_hoac_sai_dinh_dang_la_loi_chuan(client: TestClient) -> None:
    assert client.get(PATH, params={"role": "khong_co_vai_tro"}).status_code == 422
    assert client.get(PATH).status_code == 422
    assert client.get(PATH, params={"role": "BACKEND!"}).status_code == 422


def test_gh175_nguon_dung_bien_skill_rates_nhu_hoso_ky_nang() -> None:
    assert SOURCE_ENV["skill_rates"] == "HAIDO_MARKET_SOURCE_SKILL_RATES"  # không thêm biến môi trường mới


def test_ad17_gh175_response_mang_so_tin_entry_n_entry_cua_vai_tro(client: TestClient) -> None:
    """Đợt review fixes 2026-12-07 (AC3 của #115): `n` là số tin đã đọc (mẫu số, cổng 30), `n_entry` là số tin entry của vai trò."""
    for role in RULES.roles:
        body = _get(client, role)
        data, meta = body["data"], body["meta"]
        cell = meta["cells"][data["cell_id"]]
        assert data["n_entry"] == cell["n"], role
        assert data["n"] <= data["n_entry"], role
    frontend = _get(client, "frontend")["data"]
    assert (frontend["n"], frontend["n_entry"], frontend["status"]) == (20, 140, "not_enough_data")  # "đọc 20 trong 140 tin"
