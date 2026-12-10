"""AD-7, AD-17, AD-22 — `GET /api/v1/level-ladder` có lương đăng tuyển theo cấp, bản giả và bản thật (#191, #118 AC4, DEC-10 #136)."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.routes.market import SOURCE_ENV
from haido_core.config import load_rules
from tests.api.test_gh118_level_ladder_stat import (
    PATH,
    _cell,
    _client,
    _dist,
    _get,
    _rates,
    _seed,
    _snapshot,
)
from tests.steps.conftest import S

RULES = load_rules()
MIN = RULES.min_sample
TR = 1_000_000
RAW = json.loads((Path(__file__).resolve().parents[2] / "haido_api" / "fixtures" / "fake_market.json").read_text(encoding="utf-8"))
LEVELS = ["intern", "fresher", "junior", "mid", "senior", "lead"]


@pytest.fixture(scope="module")
def fake_client() -> TestClient:
    return TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV}))


def _fake(client: TestClient, role: str) -> dict:
    resp = client.get(PATH, params={"role": role})
    assert resp.status_code == 200, resp.text
    return resp.json()


def _pays(body: dict) -> dict[str, dict]:
    return {lv["level"]: lv["pay"] for lv in body["data"]["levels"]}


# ----------------------------------------------------------------------------------------------- bản giả


def test_ad17_gh191_ac1_ac2_ban_gia_backend_co_cap_ok_va_cap_chua_du(fake_client: TestClient) -> None:
    pays = _pays(_fake(fake_client, "backend"))
    assert {level: (p["status"], p["n_stated"]) for level, p in pays.items()} == {
        "intern": ("not_enough_data", 4),
        "fresher": ("not_enough_data", 3),
        "junior": ("ok", 30),  # đúng ngưỡng
        "mid": ("ok", 52),
        "senior": ("not_enough_data", 29),  # sát ngưỡng
        "lead": ("not_enough_data", 0),
    }


def test_ad5_gh191_ban_gia_ba_moc_cua_cap_ok_la_phan_vi_cua_phan_bo_trong_fixture(fake_client: TestClient) -> None:
    junior = _pays(_fake(fake_client, "backend"))["junior"]
    assert [junior[k]["value"] for k in ("p25", "p50", "p75")] == [12 * TR, 15 * TR, 17_250_000]
    assert all(junior[k]["display"] == "shown" and junior[k]["kind"] == "percentile" for k in ("p25", "p50", "p75"))
    assert junior["p25"]["cell_id"] == "vn.backend.junior"


def test_ad17_gh191_ban_gia_cap_chua_du_khong_co_so_thay_the(fake_client: TestClient) -> None:
    senior = _pays(_fake(fake_client, "backend"))["senior"]
    assert [senior[k]["value"] for k in ("p25", "p50", "p75")] == [None, None, None]
    assert all(senior[k]["display"] == "null_data" for k in ("p25", "p50", "p75"))


def test_ad17_gh191_ban_gia_vai_tro_khong_co_luong_thi_moi_cap_chua_du_voi_0(fake_client: TestClient) -> None:
    pays = _pays(_fake(fake_client, "data_engineer"))
    assert all(p["status"] == "not_enough_data" and p["n_stated"] == 0 for p in pays.values())


def test_ad17_gh191_meta_o_cap_co_salary_bang_n_stated(fake_client: TestClient) -> None:
    body = _fake(fake_client, "backend")
    for lv in body["data"]["levels"]:
        cell = body["meta"]["cells"][lv["cell_id"]]
        assert cell["n_by_measure"]["salary"] == lv["pay"]["n_stated"]
        assert cell["insufficient_by_measure"]["salary"] is (lv["pay"]["n_stated"] < MIN)


def test_ad17_gh191_hinh_pay_dung_cac_khoa_va_khong_co_chu_tu_do(fake_client: TestClient) -> None:
    body = _fake(fake_client, "backend")
    assert all(set(lv) == {"level", "count", "cell_id", "n_scanned", "pay"} for lv in body["data"]["levels"])
    for pay in _pays(body).values():
        assert set(pay) == {"status", "n_stated", "p25", "p50", "p75"}
        assert pay["status"] in {"ok", "not_enough_data"}
        assert all(set(pay[k]) == {"value", "kind", "display", "cell_id"} for k in ("p25", "p50", "p75"))


def test_ad17_gh191_ac2_ban_gia_khong_xep_vai_tro_hay_cap_theo_luong(fake_client: TestClient) -> None:
    levels = [lv["level"] for lv in _fake(fake_client, "backend")["data"]["levels"]]
    assert levels == LEVELS
    text_ = json.dumps(_fake(fake_client, "backend")["data"]).lower()
    for word in ("rank", "highest", "lowest", "best"):
        assert word not in text_


# ----------------------------------------------------------------------------------------------- bản thật


def _seed_pay(engine: Engine) -> None:
    _seed(engine)  # backend: intern 8, junior 40, mid 50, senior 31 (+3 unknown)
    _dist(engine, "backend", "junior", {10.0 * TR: 10, 20.0 * TR: 20})  # 30: ok
    _dist(engine, "backend", "mid", {15.0 * TR: 29})  # 29: chưa đủ
    _dist(engine, "backend", "senior", {30.0 * TR: 31})  # 31 = đủ, bằng cả số tin của cấp


def test_ad17_gh191_ac1_ac2_ban_that_30_la_ok_29_la_chua_du_va_x_o_ca_hai(pg_engine: Engine) -> None:
    _seed_pay(pg_engine)
    pays = _pays(_get(pg_engine))
    assert pays["junior"]["status"] == "ok" and pays["junior"]["n_stated"] == 30
    assert [pays["junior"][k]["value"] for k in ("p25", "p50", "p75")] == [10 * TR, 20 * TR, 20 * TR]
    assert pays["mid"]["status"] == "not_enough_data" and pays["mid"]["n_stated"] == 29
    assert pays["mid"]["p50"]["value"] is None
    assert pays["senior"]["status"] == "ok" and pays["senior"]["n_stated"] == 31
    assert pays["intern"]["n_stated"] == 0 and pays["lead"]["n_stated"] == 0


def test_ad17_gh191_ban_that_chi_doc_thuoc_do_salary_cua_o_toan_quoc_nhanh_all_so_nam_any(pg_engine: Engine) -> None:
    _seed_pay(pg_engine)
    _dist(pg_engine, "backend", "intern", {5.0: 8}, measure="experience_years")  # thước khác: không phải lương
    with pg_engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, years_unstated, config_version) "
                "VALUES (:d, 'backend', 'all', 'junior', '1', 'vn', 5, '{}', 0, 'v')"
            ),
            {"d": S},
        )
        conn.execute(
            text(
                "INSERT INTO haido.stat_posting_distributions (snapshot_id, role, branch, seniority, years, scope, measure, value, n) "
                "VALUES (:d, 'backend', 'all', 'junior', '1', 'vn', 'salary', 99000000, 5)"
            ),
            {"d": S},
        )  # ô mốc số năm khác: không được cộng vào ô `any`
    pays = _pays(_get(pg_engine))
    assert pays["intern"]["n_stated"] == 0 and pays["junior"]["n_stated"] == 30


def test_ad17_gh191_ban_that_snapshot_chua_co_phan_bo_nao_la_404_khong_in_0_tren_30(pg_engine: Engine) -> None:
    """Snapshot tính trước migration 0018 không có hàng `stat_posting_distributions` nào: không biết, không phải "0 tin ghi lương"."""
    _seed(pg_engine, marked=False)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"
    assert "snapshot" in resp.json()["error"]["message"].lower()


def test_ad17_gh191_ban_that_co_phan_bo_o_vai_tro_khac_thi_vai_tro_khong_co_luong_van_0_tren_30(pg_engine: Engine) -> None:
    """Snapshot đã tính phân bố (ở bất kỳ ô nào) mà cấp không có hàng lương là 0 tin ghi lương thật, không phải 404."""
    _seed(pg_engine)  # có hàng phân bố (dấu `experience_years`) nhưng không hàng lương nào ở cấp mid
    _dist(pg_engine, "backend", "junior", {10.0 * TR: 3})
    pays = _pays(_get(pg_engine))
    assert pays["mid"]["status"] == "not_enough_data" and pays["mid"]["n_stated"] == 0


def test_ad17_gh191_ban_that_so_tin_ghi_luong_lon_hon_so_tin_cua_cap_la_loi_may_chu(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _dist(pg_engine, "backend", "intern", {10.0 * TR: 9})  # intern chỉ có 8 tin
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad7_gh191_ban_that_doc_stat_posting_distributions_khong_cham_bang_tin(pg_engine: Engine) -> None:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    _seed_pay(pg_engine)
    event.listen(pg_engine, "before_cursor_execute", record)
    try:
        assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 200
    finally:
        event.remove(pg_engine, "before_cursor_execute", record)
    joined = " ".join(seen)
    assert "stat_posting_distributions" in joined
    assert "job_posting_facts" not in joined and "job_postings" not in joined and "job_observations" not in joined
    assert not any(word in joined.upper() for word in ("PERCENTILE_CONT", "MEDIAN(", "AVG(", "SUM(", "GROUP BY"))  # AD-7: phân vị tính ở Python


def test_ad17_gh191_ban_that_va_ban_gia_cung_so_thi_cung_data(pg_engine: Engine) -> None:
    """Gieo đúng số của bản giả (gồm phân bố lương) vào Postgres thì `data` và `meta.cells` của hai bản bằng nhau."""
    roles = ("backend", "data_engineer")
    _snapshot(pg_engine)
    for role in roles:
        cell = RAW["cells"][f"vn.{role}"]
        stored = RAW["level_ladder"].get(role, {})
        _cell(pg_engine, role, "all", cell["n"], cell["seniority_mix"])
        for level, n in cell["seniority_mix"].items():
            _cell(pg_engine, role, level, n)
            if level in stored and stored[level]["n_with"]:
                _rates(pg_engine, role, level, stored[level]["n_scanned"], stored[level]["n_with"])
            if level in stored:
                _dist(pg_engine, role, level, {float(v): n for v, n in stored[level].get("salary_vnd_month", {}).items()})
    fake = TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV}))
    for role in roles:
        real = _client(pg_engine).get(PATH, params={"role": role})
        mock = fake.get(PATH, params={"role": role})
        assert real.status_code == mock.status_code == 200, (role, real.text)
        assert real.json()["data"] == mock.json()["data"], role
        for cell_id, cell in mock.json()["meta"]["cells"].items():
            assert real.json()["meta"]["cells"][cell_id]["n_by_measure"] == cell["n_by_measure"], cell_id
    backend = _pays(_get(pg_engine))
    assert [p["status"] for p in backend.values()].count("ok") == 2  # có hai cấp ok thật để so, không chỉ so rỗng
