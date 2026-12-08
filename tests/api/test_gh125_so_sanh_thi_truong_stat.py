"""#125 (#240, #241), AD-7, AD-22 — `posting-check` nguồn `stat`: mục `market` đọc `stat_posting_distributions` rồi qua
`build_market` như bản giả; D1, D3 của #126 đọc số của cùng ô."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot
from tests.steps.conftest import S

RULES = load_rules()
URL = "/api/v1/posting-check"
SOURCES = ("city_shares", "skill_rates", "newcomer_roles", "learning_path", "skill_roles", "posting_check", "city_detail")
FACTS = {"company_named": "true", "duties_described": "true"}


def _client(engine: Engine) -> TestClient:
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES)
    return TestClient(create_app(dict.fromkeys(SOURCES, stat)), raise_server_exceptions=False)


def _dist(engine: Engine, level: str, measure: str, hist: dict[float, int], *, role: str = "backend", day: str = S) -> None:
    with engine.begin() as conn:
        for value, n in hist.items():
            conn.execute(
                text(
                    "INSERT INTO haido.stat_posting_distributions (snapshot_id, role, branch, seniority, years, scope, measure, value, n) "
                    "VALUES (:d, :r, 'all', :s, 'any', 'vn', :m, :v, :n)"
                ),
                {"d": day, "r": role, "s": level, "m": measure, "v": value, "n": n},
            )


def _seed(engine: Engine) -> None:
    """Ô backend × junior: n 80, 60 tin quét kỹ năng, 30 tin ghi số năm (10 × 0, 10 × 1, 10 × 2). Ô mọi cấp: 500 / 400 / 150."""
    _snapshot(engine)
    _cell(engine, "backend", "junior", 80, 60, {"java": 36, "sql": 12, "git": 3})
    _cell(engine, "backend", "all", 500, 400, {"java": 200, "sql": 80, "git": 10})
    _dist(engine, "junior", "experience_years", {0.0: 10, 1.0: 10, 2.0: 10})
    _dist(engine, "junior", "skill_count", {1.0: 10, 2.0: 20, 3.0: 20, 6.0: 10})
    _dist(engine, "all", "experience_years", {0.0: 50, 2.0: 50, 4.0: 50})
    _dist(engine, "all", "skill_count", {2.0: 100, 4.0: 200, 8.0: 100})


def _get(client: TestClient, **extra: str) -> dict[str, Any]:
    params = {"role": "backend", "level": "junior", "skills": "java,sql,git"} | extra
    resp = client.get(URL, params=params)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _sign(body: dict[str, Any], code: str) -> dict[str, Any]:
    return next(s for s in body["data"]["warnings"]["signs"] if s["code"] == code)


def test_fr30_gh240_ac1_so_nam_va_so_ky_nang_la_phan_vi_tu_bang_phan_bo(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), years_min="1")
    market, meta = body["data"]["market"], body["meta"]
    assert market["status"] == "ready" and market["cell_id"] == "vn.backend.junior" and market["note"] == "comparisons_not_verdict"
    years = market["years"]
    assert years["state"] == "compared" and years["percentile"]["value"] == 50
    assert years["ci_low"]["value"] <= 50 <= years["ci_high"]["value"]  # 30 <= n < 100: có khoảng tin cậy
    skills = market["skill_count"]  # tin có 3 kỹ năng: 100 × (30 nhỏ hơn + 20 / 2) / 60 = 66,7 → 67
    assert skills["state"] == "compared" and skills["percentile"]["value"] == 67
    cell = meta["cells"]["vn.backend.junior"]
    assert cell["n_by_measure"] == {"skill_count": 60, "experience_years": 30, "salary": 0}
    assert cell["insufficient_by_measure"] == {"skill_count": False, "experience_years": False, "salary": True}


def test_fr30_gh241_ac3_luong_vnd_khi_o_chua_co_luong_la_not_enough_data_0_tren_30(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), salary_min="15000000", salary_max="20000000", salary_currency="vnd", salary_period="month")
    salary = body["data"]["market"]["salary"]
    assert salary["state"] == "not_enough_data" and salary["converted"]["max_vnd_month"] == 20_000_000
    assert salary["low"]["display"] == "null_data"
    assert body["meta"]["cells"]["vn.backend.junior"]["n_by_measure"]["salary"] == 0


def test_fr30_gh241_luong_co_hang_trong_bang_thi_so_voi_p25_p75(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _dist(pg_engine, "junior", "salary", {10_000_000.0: 10, 15_000_000.0: 10, 20_000_000.0: 10})
    body = _get(_client(pg_engine), salary_max="9000000", salary_currency="vnd", salary_period="month")
    salary = body["data"]["market"]["salary"]
    assert salary["state"] == "compared" and salary["position"] == "below"
    assert salary["low"]["value"] == 10_000_000 and salary["high"]["value"] == 20_000_000
    assert body["meta"]["cells"]["vn.backend.junior"]["n_by_measure"]["salary"] == 30


def test_fr30_gh240_ac2_o_duoi_30_tin_ghi_so_nam_la_not_enough_data(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", 80, 60, {"java": 36})
    _dist(pg_engine, "junior", "experience_years", {1.0: 29})
    _dist(pg_engine, "junior", "skill_count", {2.0: 60})
    body = _get(_client(pg_engine), years_min="1")
    assert body["data"]["market"]["years"]["state"] == "not_enough_data"
    assert body["data"]["market"]["years"]["percentile"]["display"] == "null_data"
    assert body["meta"]["cells"]["vn.backend.junior"]["n_by_measure"]["experience_years"] == 29


def test_fr30_gh240_cap_khong_co_o_quay_ve_doc_phan_bo_cua_o_moi_cap(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), level="senior", years_min="2")
    market = body["data"]["market"]
    assert market["cell_id"] == "vn.backend" == body["data"]["cell_id"]
    assert market["years"]["state"] == "compared" and market["years"]["ci_low"] is None  # n = 150 >= 100
    assert body["meta"]["cells"]["vn.backend"]["n_by_measure"] == {"skill_count": 400, "experience_years": 150, "salary": 0}
    assert body["meta"]["cells"]["vn.backend"]["fallback_label"]


def test_gh125_snapshot_co_bang_nhung_o_khong_co_hang_la_not_enough_data_khong_phai_not_ready(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", 80, 0, {"java": 0})  # chưa tin nào quét kỹ năng, không tin nào ghi số năm
    _cell(pg_engine, "backend", "all", 80, 0, {"java": 0})
    _cell(pg_engine, "qa", "junior", 50, 40, {"java": 4})
    _dist(pg_engine, "junior", "skill_count", {1.0: 40}, role="qa")  # snapshot đã tính phân bố (sau 0018)
    body = _get(_client(pg_engine), years_min="1")
    market = body["data"]["market"]
    assert market["status"] == "ready" and market["cell_id"] == body["data"]["cell_id"]
    assert body["meta"]["cells"][market["cell_id"]]["n_by_measure"] == {"skill_count": 0, "experience_years": 0, "salary": 0}
    assert market["years"]["state"] == "not_enough_data" and market["skill_count"]["state"] == "not_enough_data"


def test_gh125_snapshot_tinh_truoc_0018_khong_co_hang_nao_thi_market_not_ready(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", 80, 60, {"java": 36})
    market = _get(_client(pg_engine), years_min="1")["data"]["market"]
    assert market == {"status": "not_ready", "cell_id": None, "years": None, "skill_count": None, "salary": None, "note": None}


def test_ad22_gh125_tong_so_ky_nang_lech_n_scanned_la_loi_may_chu(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "junior", 80, 60, {"java": 36})
    _dist(pg_engine, "junior", "skill_count", {2.0: 59})  # skill-rates nói 60 tin đã quét
    resp = _client(pg_engine).get(URL, params={"role": "backend", "level": "junior", "skills": "java"})
    assert resp.status_code == 500


def test_gh125_luong_usd_khi_chua_co_ty_gia_cua_snapshot_khong_lam_500(pg_engine: Engine) -> None:
    """#104 còn mở: nguồn `stat` chưa có tỷ giá, nên không quy đổi được lương USD; mục market về `not_ready` thay vì đoán tỷ giá."""
    _seed(pg_engine)
    body = _get(_client(pg_engine), salary_max="1000", salary_currency="usd", salary_period="month")
    assert body["data"]["market"]["status"] == "not_ready"


def test_fr31_gh125_d1_d3_danh_gia_duoc_khi_o_du_tin(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _dist(pg_engine, "junior", "salary", {10_000_000.0: 10, 15_000_000.0: 10, 20_000_000.0: 10})
    client = _client(pg_engine)
    wide = _get(client, skills="java,sql,git,docker,python,linux", **FACTS)  # 6 kỹ năng >= P90 (6)
    d1 = _sign(wide, "d1_wide_skills")
    assert d1["status"] == "triggered" and d1["fact"]["p90"]["value"] == 6
    calm = _get(client, skills="java", **FACTS)
    assert _sign(calm, "d1_wide_skills")["status"] == "not_triggered"
    low_pay = _get(
        client, skills="java,sql,git,docker", salary_max="9000000", salary_currency="vnd", salary_period="month", **FACTS
    )  # 4 kỹ năng >= P75 (3), lương trần 9 triệu <= P25 (10 triệu)
    d3 = _sign(low_pay, "d3_high_req_low_pay")
    assert d3["status"] == "triggered" and d3["fact"]["p25_salary"]["value"] == 10_000_000


def test_fr31_gh125_d3_khong_danh_gia_duoc_khi_o_chua_du_tin_co_luong(pg_engine: Engine) -> None:
    _seed(pg_engine)  # không có hàng lương: 0/30
    body = _get(_client(pg_engine), skills="java,sql,git,docker", salary_max="9000000", salary_currency="vnd", salary_period="month", **FACTS)
    d3 = _sign(body, "d3_high_req_low_pay")
    assert d3["status"] != "triggered" and d3["reason"] == "not_enough_data"
    assert _sign(body, "d1_wide_skills")["reason"] is None  # D1 vẫn đánh giá được: 60 tin đã quét


def test_ad7_gh125_api_chi_doc_bang_stat_khong_dong_vao_bang_tin(pg_engine: Engine) -> None:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    _seed(pg_engine)
    event.listen(pg_engine, "before_cursor_execute", record)
    try:
        _get(_client(pg_engine), years_min="1")
    finally:
        event.remove(pg_engine, "before_cursor_execute", record)
    joined = " ".join(seen)
    assert "stat_posting_distributions" in joined
    assert "job_posting_facts" not in joined and "job_postings" not in joined and "job_observations" not in joined


def test_ad22_gh125_cung_query_cung_so_va_dung_chung_build_market_voi_ban_gia(pg_engine: Engine) -> None:
    import haido_api.fake_market as fm
    import haido_api.stat_market as sm

    assert sm.build_market is fm.build_market
    _seed(pg_engine)
    client = _client(pg_engine)
    params = {"years_min": "1", "salary_max": "9000000", "salary_currency": "vnd", "salary_period": "month"} | FACTS
    assert _get(client, **params) == _get(client, **params)
