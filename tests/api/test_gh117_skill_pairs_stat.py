"""AD-7, AD-17 — `GET /api/v1/skill-pairs` bản thật đọc `stat_skill_pairs` (#185, #117)."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.steps.conftest import S

PATH = "/api/v1/skill-pairs"
RULES = load_rules()


def _client(engine: Engine) -> TestClient:
    fake = FakeMarket()
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES)
    app = create_app({"city_shares": fake, "skill_rates": stat, "newcomer_roles": fake, "learning_path": fake, "skill_roles": fake, "posting_check": fake, "city_detail": fake})
    return TestClient(app, raise_server_exceptions=False)


def _snapshot(engine: Engine, day: str = S, status: str = "published") -> None:
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status, sources_failed) VALUES (:d, :s, '{}')"), {"d": day, "s": status})
        for source in ("itviec", "topcv"):
            conn.execute(text("INSERT INTO haido.stat_sources (snapshot_id, source) VALUES (:d, :s)"), {"d": day, "s": source})


def _cell(engine: Engine, role: str, n: int, day: str = S) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, years_unstated, config_version) "
                "VALUES (:d, :r, 'all', 'entry', 'any', 'vn', :n, CAST(:mix AS jsonb), 0, 'v')"
            ),
            {"d": day, "r": role, "n": n, "mix": json.dumps({"junior": n})},
        )


def _rates(engine: Engine, role: str, scanned: int, day: str = S, seniority: str = "entry") -> None:
    """Một hàng `stat_skill_rates` của ô (cùng `n_scanned` ở mọi hàng của ô, #101); ô `stat_cells` phải có trước."""
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_skill_rates (snapshot_id, role, branch, seniority, years, scope, skill, n_with, n_scanned, rate, vocab_version) "
                "VALUES (:d, :r, 'all', :s, 'any', 'vn', 'java', 1, :n, :x, 'v')"
            ),
            {"d": day, "r": role, "s": seniority, "n": scanned, "x": 1 / scanned if scanned else 0.0},
        )


def _pair(engine: Engine, role: str, a: str, b: str, both: int, scanned: int, day: str = S) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_skill_pairs (snapshot_id, role, skill_a, skill_b, n_both, n_scanned, vocab_version) "
                "VALUES (:d, :r, :a, :b, :n, :s, 'v')"
            ),
            {"d": day, "r": role, "a": a, "b": b, "n": both, "s": scanned},
        )


def _seed(engine: Engine, scanned: int = 40) -> None:
    _snapshot(engine)
    _cell(engine, "backend", 52)
    _rates(engine, "backend", scanned)
    _pair(engine, "backend", "java", "sql", 20, scanned)
    _pair(engine, "backend", "git", "java", 20, scanned)
    _pair(engine, "backend", "java", "spring_boot", 25, scanned)
    _pair(engine, "backend", "docker", "sql", 3, scanned)
    _pair(engine, "backend", "git", "sql", 4, scanned)


def test_ad17_gh117_thu_tu_dem_giam_dan_roi_ma_va_share_la_count_chia_n(pg_engine: Engine) -> None:
    _seed(pg_engine)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    data = body["data"]
    assert data["status"] == "ok" and data["n"] == 40 and data["n_entry"] == 52 and data["cell_id"] == "vn.backend.entry"
    got = [(p["skills"][0]["code"], p["skills"][1]["code"], p["count"]) for p in data["pairs"]]
    assert got == [("java", "spring_boot", 25), ("git", "java", 20), ("java", "sql", 20), ("git", "sql", 4), ("docker", "sql", 3)]
    assert data["pairs"][0]["share"]["value"] == 25 / 40 and data["pairs"][0]["share"]["kind"] == "pair_share"
    meta = body["meta"]
    assert meta["cells"]["vn.backend.entry"]["n"] == 52
    assert meta["cells"]["vn.backend.entry"]["n_by_measure"] == {"skill_count": 40}
    assert meta["snapshot_date"] == S and meta["sources"] == ["itviec", "topcv"]


def test_ad17_gh117_loc_theo_ky_nang_dat_ky_nang_do_o_dau_cap(pg_engine: Engine) -> None:
    _seed(pg_engine)
    data = _client(pg_engine).get(PATH, params={"role": "backend", "skill": "sql"}).json()["data"]
    assert data["skill"]["code"] == "sql"
    got = [(p["skills"][0]["code"], p["skills"][1]["code"], p["count"]) for p in data["pairs"]]
    assert got == [("sql", "java", 20), ("sql", "git", 4), ("sql", "docker", 3)]


def test_ad17_gh117_gioi_han_10_cap(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", 52)
    _rates(pg_engine, "backend", 40)
    for i, other in enumerate(["docker", "git", "kafka", "mysql", "nodejs", "postgresql", "redis", "rest_api", "sql", "spring_boot", "linux", "react"]):
        _pair(pg_engine, "backend", *sorted(("java", other)), 30 - i, 40)
    data = _client(pg_engine).get(PATH, params={"role": "backend"}).json()["data"]
    assert len(data["pairs"]) == 10 and data["pairs"][0]["count"] == 30


def test_ad17_gh117_duoi_30_not_enough_data_pairs_rong(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", 52)
    _rates(pg_engine, "backend", 12)
    # aggregate không ghi hàng dưới ngưỡng; ở đây chỉ có hàng của vai trò khác để snapshot có cặp
    _cell(pg_engine, "qa", 80)
    _rates(pg_engine, "qa", 60)
    _pair(pg_engine, "qa", "java", "sql", 20, 60)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "not_enough_data" and data["pairs"] == [] and data["n"] == 12 and data["n_entry"] == 52


def test_ad17_gh117_ok_nhung_khong_cap_nao_cua_ky_nang(pg_engine: Engine) -> None:
    _seed(pg_engine)
    data = _client(pg_engine).get(PATH, params={"role": "backend", "skill": "python"}).json()["data"]
    assert data["status"] == "ok" and data["pairs"] == [] and data["skill"]["code"] == "python"


def test_ad17_gh117_ky_nang_la_404_unknown_skill(pg_engine: Engine) -> None:
    _seed(pg_engine)
    resp = _client(pg_engine).get(PATH, params={"role": "backend", "skill": "khong_co_ky_nang_nay"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_skill"


def test_ad17_gh117_chua_co_snapshot_nao_co_cap_thi_404_unknown_cell(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", 52)
    _rates(pg_engine, "backend", 40)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_ad17_gh117_snapshot_open_khong_duoc_doc(pg_engine: Engine) -> None:
    _snapshot(pg_engine, status="open")
    _cell(pg_engine, "backend", 52)
    _rates(pg_engine, "backend", 40)
    _pair(pg_engine, "backend", "java", "sql", 10, 40)
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 404


def test_ad7_gh117_api_chi_doc_stat_khong_dong_vao_job_posting_facts(pg_engine: Engine) -> None:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    _seed(pg_engine)
    event.listen(pg_engine, "before_cursor_execute", record)
    try:
        assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 200
    finally:
        event.remove(pg_engine, "before_cursor_execute", record)
    joined = " ".join(seen)
    assert "stat_skill_pairs" in joined
    assert "job_posting_facts" not in joined and "job_postings" not in joined and "job_observations" not in joined


def test_ad17_gh117_hang_hong_n_scanned_lon_hon_n_cua_o_la_loi_may_chu(pg_engine: Engine) -> None:
    _seed(pg_engine, scanned=60)  # 60 > n = 52
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad17_gh117_n_scanned_cua_cap_lech_skill_rates_la_loi_may_chu(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", 52)
    _rates(pg_engine, "backend", 40)
    _pair(pg_engine, "backend", "java", "sql", 20, 38)  # skill_rates nói 40 cụm đã quét
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad17_gh117_cung_snapshot_voi_skill_rates_khong_tron_hai_snapshot(pg_engine: Engine) -> None:
    old, new = "2026-06-01", S
    _snapshot(pg_engine, old)
    _cell(pg_engine, "backend", 40, day=old)
    _rates(pg_engine, "backend", 31, day=old)
    _pair(pg_engine, "backend", "java", "sql", 9, 31, day=old)
    _snapshot(pg_engine, new)  # mới hơn, chưa có vai trò nào đủ mẫu nên không có hàng cặp nào: đây là snapshot của skill-rates
    _cell(pg_engine, "backend", 52, day=new)
    _rates(pg_engine, "backend", 20, day=new)
    body = _client(pg_engine).get(PATH, params={"role": "backend"}).json()
    assert body["meta"]["snapshot_date"] == new
    assert body["data"]["status"] == "not_enough_data" and body["data"]["n"] == 20 and body["data"]["pairs"] == []  # không rơi về bản cũ


def test_ad17_gh117_snapshot_moi_nhat_chua_tinh_cap_va_co_o_du_mau_thi_404_du_con_ban_cu_co_cap(pg_engine: Engine) -> None:
    old, new = "2026-06-01", S
    _snapshot(pg_engine, old)
    _cell(pg_engine, "backend", 52, day=old)
    _rates(pg_engine, "backend", 40, day=old)
    _pair(pg_engine, "backend", "java", "sql", 20, 40, day=old)
    _snapshot(pg_engine, new)  # công bố trước 0017: có skill-rates đủ mẫu nhưng không có hàng cặp nào
    _cell(pg_engine, "backend", 52, day=new)
    _rates(pg_engine, "backend", 40, day=new)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_ad17_gh117_snapshot_moi_nhat_khong_o_nao_du_mau_va_khong_cap_thi_phuc_vu_not_enough_data(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "game", 43)
    _rates(pg_engine, "game", 12)
    resp = _client(pg_engine).get(PATH, params={"role": "game"})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "not_enough_data" and data["n"] == 12 and data["n_entry"] == 43 and data["pairs"] == []


def test_ad17_gh117_ma_ky_nang_cu_ngoai_tu_vung_bi_bo_khong_lam_500(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _pair(pg_engine, "backend", "java", "zz_da_bo_khoi_tu_vung", 39, 40)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 200, resp.text
    got = [p["skills"][1]["code"] for p in resp.json()["data"]["pairs"] if p["skills"][0]["code"] == "java"]
    assert "zz_da_bo_khoi_tu_vung" not in got and len(resp.json()["data"]["pairs"]) == 5
