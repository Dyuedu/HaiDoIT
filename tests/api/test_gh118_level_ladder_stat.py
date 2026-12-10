"""AD-7, AD-17 — `GET /api/v1/level-ladder` bản thật đọc `stat_cells` và `stat_skill_rates` (#189, #190, US-A9 #118)."""

import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.routes.market import SOURCE_ENV
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.steps.conftest import S

PATH = "/api/v1/level-ladder"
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


def _cell(
    engine: Engine, role: str, seniority: str, n: int, mix: dict[str, int] | None = None, day: str = S, *, marked: bool = True
) -> None:
    """Ô `stat_cells`. Ô mọi cấp kèm một hàng phân bố `experience_years` làm dấu "snapshot đã tính phân bố" (#191: không có hàng nào là 404);
    `marked=False` dựng snapshot tính trước migration 0018."""
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, years_unstated, config_version) "
                "VALUES (:d, :r, 'all', :s, 'any', 'vn', :n, CAST(:mix AS jsonb), 0, 'v')"
            ),
            {"d": day, "r": role, "s": seniority, "n": n, "mix": json.dumps(mix if mix is not None else ({seniority: n} if seniority != "all" else {}))},
        )
    if marked and seniority == "all":
        _dist(engine, role, "all", {1.0: 1}, measure="experience_years", day=day)


def _rates(engine: Engine, role: str, seniority: str, scanned: int, rates: dict[str, int], day: str = S) -> None:
    """`rates[kỹ năng] = n_with` của ô `(role, seniority)`; ô `stat_cells` phải có trước. Mọi hàng của ô cùng `n_scanned` (#101)."""
    with engine.begin() as conn:
        for skill, n_with in rates.items():
            conn.execute(
                text(
                    "INSERT INTO haido.stat_skill_rates (snapshot_id, role, branch, seniority, years, scope, skill, n_with, n_scanned, rate, vocab_version) "
                    "VALUES (:d, :r, 'all', :s, 'any', 'vn', :k, :w, :n, :x, 'v')"
                ),
                {"d": day, "r": role, "s": seniority, "k": skill, "w": n_with, "n": scanned, "x": n_with / scanned},
            )


def _dist(engine: Engine, role: str, level: str, hist: dict[float, int], measure: str = "salary", day: str = S) -> None:
    """(#191) Hàng `stat_posting_distributions` của ô `(role, level)`; ô `stat_cells` phải có trước."""
    with engine.begin() as conn:
        for value, n in hist.items():
            conn.execute(
                text(
                    "INSERT INTO haido.stat_posting_distributions (snapshot_id, role, branch, seniority, years, scope, measure, value, n) "
                    "VALUES (:d, :r, 'all', :s, 'any', 'vn', :m, :v, :n)"
                ),
                {"d": day, "r": role, "s": level, "m": measure, "v": value, "n": n},
            )


MIX = {"intern": 8, "junior": 40, "mid": 50, "senior": 31, "unknown": 3}


def _seed(engine: Engine, day: str = S, *, marked: bool = True) -> None:
    _snapshot(engine, day)
    _cell(engine, "backend", "all", sum(MIX.values()), MIX, day, marked=marked)
    for level, n in MIX.items():
        if level != "unknown":
            _cell(engine, "backend", level, n, day=day)
    _rates(engine, "backend", "intern", 8, {"java": 4}, day)
    _rates(engine, "backend", "junior", 40, {"java": 20, "sql": 10, "git": 8}, day)
    _rates(engine, "backend", "mid", 50, {"java": 40, "sql": 10, "git": 30, "docker": 25}, day)
    _rates(engine, "backend", "senior", 29, {"java": 29, "docker": 20}, day)


def _get(engine: Engine, **params: str) -> dict:
    resp = _client(engine).get(PATH, params={"role": "backend", **params})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_ad17_gh118_ac1_so_tin_moi_cap_tu_seniority_mix_thieu_la_0_va_n_total(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(pg_engine)
    data = body["data"]
    assert {lv["level"]: lv["count"] for lv in data["levels"]} == {"intern": 8, "fresher": 0, "junior": 40, "mid": 50, "senior": 31, "lead": 0}
    assert data["n_total"] == 132 and data["cell_id"] == "vn.backend" and body["meta"]["cells"]["vn.backend"]["n"] == 132
    assert [lv["cell_id"] for lv in data["levels"]][:3] == ["vn.backend.intern", "vn.backend.fresher", "vn.backend.junior"]
    assert body["meta"]["snapshot_date"] == S and body["meta"]["sources"] == ["itviec", "topcv"]


def test_ad17_gh118_ac2_ac3_buoc_theo_n_scanned_29_va_30(pg_engine: Engine) -> None:
    _seed(pg_engine)
    data = _get(pg_engine)["data"]
    steps = {s["lower"]: s for s in data["steps"]}
    scanned = {lv["level"]: lv["n_scanned"] for lv in data["levels"]}
    assert scanned == {"intern": 8, "fresher": 0, "junior": 40, "mid": 50, "senior": 29, "lead": 0}
    assert steps["junior"]["status"] == "ok"  # 40 và 50
    assert steps["mid"]["status"] == "not_enough_data" and steps["mid"]["skills"] == []  # senior có 29 quét dù có 31 tin
    assert steps["intern"]["status"] == steps["fresher"]["status"] == steps["senior"]["status"] == "not_enough_data"


def test_ad5_gh118_ky_nang_tang_theo_muc_tang_roi_ty_le_cap_tren_chi_ky_nang_tang(pg_engine: Engine) -> None:
    _seed(pg_engine)
    step = next(s for s in _get(pg_engine)["data"]["steps"] if s["lower"] == "junior")
    got = [(i["skill"]["code"], i["lower"]["value"], i["upper"]["value"]) for i in step["skills"]]
    # java 0.5 -> 0.8 (+0.3), git 0.2 -> 0.6 (+0.4), docker 0 -> 0.5 (+0.5); sql 0.25 -> 0.2 giảm: loại
    assert got == [("docker", 0.0, 0.5), ("git", 0.2, 0.6), ("java", 0.5, 0.8)]
    assert step["skills"][0]["lower"]["cell_id"] == "vn.backend.junior" and step["skills"][0]["upper"]["cell_id"] == "vn.backend.mid"


def test_ad5_gh118_toi_da_5_ky_nang_moi_buoc(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    mix = {"junior": 40, "mid": 50}
    _cell(pg_engine, "backend", "all", 90, mix)
    for level, n in mix.items():
        _cell(pg_engine, "backend", level, n)
    _rates(pg_engine, "backend", "junior", 40, {"java": 1})
    _rates(pg_engine, "backend", "mid", 50, {c: 2 + i for i, c in enumerate(["java", "sql", "git", "docker", "redis", "kafka", "linux", "mysql"])})
    step = next(s for s in _get(pg_engine)["data"]["steps"] if s["lower"] == "junior")
    assert len(step["skills"]) == 5


def test_ad5_gh118_ok_nhung_khong_ky_nang_tang_la_ok_va_rong(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    mix = {"junior": 40, "mid": 50}
    _cell(pg_engine, "backend", "all", 90, mix)
    for level, n in mix.items():
        _cell(pg_engine, "backend", level, n)
    _rates(pg_engine, "backend", "junior", 40, {"java": 20})
    _rates(pg_engine, "backend", "mid", 50, {"java": 25})  # 0.5 -> 0.5
    step = next(s for s in _get(pg_engine)["data"]["steps"] if s["lower"] == "junior")
    assert step["status"] == "ok" and step["skills"] == []


def test_ad17_gh118_ma_ky_nang_ngoai_tu_vung_bi_bo_khong_lam_500(pg_engine: Engine) -> None:
    _seed(pg_engine)
    with pg_engine.begin() as conn:
        for level, n in (("junior", 40), ("mid", 50)):
            conn.execute(
                text(
                    "INSERT INTO haido.stat_skill_rates (snapshot_id, role, branch, seniority, years, scope, skill, n_with, n_scanned, rate, vocab_version) "
                    "VALUES (:d, 'backend', 'all', :s, 'any', 'vn', 'zz_da_bo_khoi_tu_vung', :w, :n, :x, 'v')"
                ),
                {"d": S, "s": level, "w": 0 if level == "junior" else n, "n": n, "x": 0.0 if level == "junior" else 1.0},
            )
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 200, resp.text
    step = next(s for s in resp.json()["data"]["steps"] if s["lower"] == "junior")
    assert "zz_da_bo_khoi_tu_vung" not in [i["skill"]["code"] for i in step["skills"]] and len(step["skills"]) == 3


def test_ad17_gh118_chua_co_snapshot_nao_la_404_unknown_cell(pg_engine: Engine) -> None:
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_ad17_gh118_vai_tro_khong_co_o_mon_cap_la_404_unknown_cell(pg_engine: Engine) -> None:
    _seed(pg_engine)
    resp = _client(pg_engine).get(PATH, params={"role": "qa"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_ad17_gh118_snapshot_open_khong_duoc_doc(pg_engine: Engine) -> None:
    _seed(pg_engine)
    with pg_engine.begin() as conn:
        conn.execute(text("UPDATE haido.snapshots SET status = 'open' WHERE snapshot_id = :d"), {"d": S})
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 404


def test_ad17_gh118_role_all_la_422(pg_engine: Engine) -> None:
    _seed(pg_engine)
    assert _client(pg_engine).get(PATH, params={"role": "all"}).status_code == 422


def test_ad17_gh118_mot_snapshot_duy_nhat_cung_snapshot_voi_skill_rates_khong_tron(pg_engine: Engine) -> None:
    old, new = "2026-06-01", S
    _seed(pg_engine, old)  # bản cũ đầy đủ
    _snapshot(pg_engine, new)  # mới hơn: có tỷ lệ kỹ năng nhưng ít tin hơn; đây là snapshot của skill-rates
    _cell(pg_engine, "backend", "all", 20, {"junior": 20})
    _cell(pg_engine, "backend", "junior", 20)
    _rates(pg_engine, "backend", "junior", 20, {"java": 10})
    body = _get(pg_engine)
    assert body["meta"]["snapshot_date"] == new
    assert body["data"]["n_total"] == 20
    assert {lv["level"]: lv["count"] for lv in body["data"]["levels"]}["mid"] == 0  # không lấy số của bản cũ
    assert all(s["status"] == "not_enough_data" for s in body["data"]["steps"])


def test_ad17_gh118_cap_chua_co_hang_ty_le_co_n_scanned_0_nhung_van_co_so_tin(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "all", 60, {"junior": 30, "mid": 30})
    _cell(pg_engine, "backend", "junior", 30)
    _rates(pg_engine, "backend", "junior", 30, {"java": 1})
    data = _get(pg_engine)["data"]
    mid = next(lv for lv in data["levels"] if lv["level"] == "mid")
    assert mid["count"] == 30 and mid["n_scanned"] == 0


def test_ad17_gh118_n_scanned_lon_hon_so_tin_cua_cap_la_loi_may_chu(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "all", 40, {"junior": 40})
    _cell(pg_engine, "backend", "junior", 40)
    _rates(pg_engine, "backend", "junior", 41, {"java": 1})
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad17_gh118_n_scanned_khong_thong_nhat_trong_mot_o_la_loi_may_chu(pg_engine: Engine) -> None:
    _seed(pg_engine)
    with pg_engine.begin() as conn:
        conn.execute(text("UPDATE haido.stat_skill_rates SET n_scanned = 39 WHERE role = 'backend' AND seniority = 'junior' AND skill = 'git'"))
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad7_gh118_api_chi_doc_stat_khong_dong_vao_job_posting_facts(pg_engine: Engine) -> None:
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
    assert "stat_cells" in joined and "stat_skill_rates" in joined
    assert "job_posting_facts" not in joined and "job_postings" not in joined and "job_observations" not in joined


def test_ad17_gh118_envelope_hop_dong_va_meta_o_cap(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(pg_engine)
    cells = body["meta"]["cells"]
    assert cells["vn.backend.senior"]["n"] == 31 and cells["vn.backend.senior"]["n_by_measure"] == {"skill_count": 29, "salary": 0}
    assert cells["vn.backend.senior"]["insufficient_by_measure"] == {"skill_count": True, "salary": True}
    assert cells["vn.backend.lead"]["n"] == 0 and body["meta"]["thresholds"]["min_sample"] == 30


def test_ad17_gh118_cap_la_trong_seniority_mix_bi_bo_route_van_200(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "all", 47, {"junior": 40, "principal": 5, "unknown": 2})
    _cell(pg_engine, "backend", "junior", 40)
    _rates(pg_engine, "backend", "junior", 40, {"java": 1})
    data = _get(pg_engine)["data"]
    assert data["n_total"] == 47 and [lv["level"] for lv in data["levels"]] == ["intern", "fresher", "junior", "mid", "senior", "lead"]
    assert {lv["level"]: lv["count"] for lv in data["levels"]}["junior"] == 40


def test_ad17_gh118_ban_that_va_ban_gia_cung_so_thi_cung_data(pg_engine: Engine) -> None:
    """US2 scenario 6: gieo vào Postgres đúng số của bản giả (`seniority_mix` của ô và `n_scanned`, `n_with` từng cấp) thì `data` bằng nhau."""
    raw = json.loads((Path(__file__).resolve().parents[2] / "haido_api" / "fixtures" / "fake_market.json").read_text(encoding="utf-8"))
    roles = ("backend", "data_engineer")
    _snapshot(pg_engine)
    for role in roles:
        cell = raw["cells"][f"vn.{role}"]
        stored = raw["level_ladder"].get(role, {})
        _cell(pg_engine, role, "all", cell["n"], cell["seniority_mix"])
        for level, n in cell["seniority_mix"].items():
            _cell(pg_engine, role, level, n)
            if level in stored and stored[level]["n_with"]:
                _rates(pg_engine, role, level, stored[level]["n_scanned"], stored[level]["n_with"])
            if level in stored:  # #191: phân bố lương đăng tuyển của cấp, để `pay` của hai bản cũng bằng nhau
                _dist(pg_engine, role, level, {float(v): n for v, n in stored[level].get("salary_vnd_month", {}).items()})
    for role in roles:
        real = _client(pg_engine).get(PATH, params={"role": role})
        fake = TestClient(create_app({op: FakeMarket() for op in SOURCE_ENV})).get(PATH, params={"role": role})
        assert real.status_code == fake.status_code == 200, (role, real.text)
        assert real.json()["data"] == fake.json()["data"], role
        if role == "backend":
            assert sum(s["status"] == "ok" for s in real.json()["data"]["steps"]) == 2  # có bước ok thật để so, không chỉ so rỗng
