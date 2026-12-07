"""AD-7, AD-17 — `GET /api/v1/language-shares` bản thật đọc `stat_language_shares` (#175, #177, #115)."""

import json

from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.steps.conftest import S

PATH = "/api/v1/language-shares"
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


def _lang(engine: Engine, role: str, language: str, required: int, plus: int, scanned: int, day: str = S) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_language_shares (snapshot_id, role, language, n_required, n_plus, n_scanned, config_version) "
                "VALUES (:d, :r, :l, :q, :p, :s, 'v')"
            ),
            {"d": day, "r": role, "l": language, "q": required, "p": plus, "s": scanned},
        )


def _seed_backend(engine: Engine, scanned: int = 40) -> None:
    _snapshot(engine)
    _cell(engine, "backend", 52)
    required, plus = (10, 12) if scanned >= 22 else (5, 6)  # CHECK: bắt buộc + điểm cộng không vượt n_scanned
    _lang(engine, "backend", "english", required, plus, scanned)
    _lang(engine, "backend", "japanese", 1, 3, scanned)


def test_ad17_gh175_ba_phan_cong_dung_1_0_va_dem_khop_bang(pg_engine: Engine) -> None:
    _seed_backend(pg_engine)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "ok" and data["n"] == 40 and data["cell_id"] == "vn.backend.entry"
    en, ja = data["languages"]
    assert (en["language"], ja["language"]) == ("english", "japanese")
    assert (en["required"]["count"], en["plus"]["count"], en["absent"]["count"]) == (10, 12, 18)
    assert (ja["required"]["count"], ja["plus"]["count"], ja["absent"]["count"]) == (1, 3, 36)
    import math

    for lang in (en, ja):
        assert math.fsum(lang[k]["share"]["value"] for k in ("required", "plus", "absent")) == 1.0
    meta = resp.json()["meta"]
    assert meta["cells"]["vn.backend.entry"]["n"] == 52
    assert meta["cells"]["vn.backend.entry"]["n_by_measure"] == {"language_scanned": 40}
    assert meta["snapshot_date"] == S and meta["sources"] == ["itviec", "topcv"]


def test_ad17_gh175_duoi_30_tra_not_enough_data(pg_engine: Engine) -> None:
    _seed_backend(pg_engine, scanned=20)
    data = _client(pg_engine).get(PATH, params={"role": "backend"}).json()["data"]
    assert data["status"] == "not_enough_data" and data["n"] == 20 and data["languages"] == []


def test_ad17_gh175_dung_30_du_mau(pg_engine: Engine) -> None:
    _seed_backend(pg_engine, scanned=30)
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).json()["data"]["status"] == "ok"


def test_gh175_chua_co_snapshot_nao_co_ngoai_ngu_thi_404_unknown_cell(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", 52)  # có ô nhưng chưa có hàng ngoại ngữ (snapshot trước 0012)
    resp = _client(pg_engine).get(PATH, params={"role": "backend"})
    assert resp.status_code == 404 and resp.json()["error"]["code"] == "unknown_cell"


def test_gh175_snapshot_open_khong_duoc_doc(pg_engine: Engine) -> None:
    _snapshot(pg_engine, status="open")
    _cell(pg_engine, "backend", 52)
    _lang(pg_engine, "backend", "english", 1, 1, 40)
    _lang(pg_engine, "backend", "japanese", 1, 1, 40)
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 404


def test_gh175_lay_snapshot_moi_nhat_co_ngoai_ngu(pg_engine: Engine) -> None:
    _seed_backend(pg_engine)
    _snapshot(pg_engine, "2026-11-10")  # mới hơn nhưng chưa có ngoại ngữ
    _cell(pg_engine, "backend", 99, "2026-11-10")
    body = _client(pg_engine).get(PATH, params={"role": "backend"}).json()
    assert body["meta"]["snapshot_date"] == S


def test_ad7_gh175_api_chi_doc_stat_khong_dong_vao_job_posting_facts(pg_engine: Engine) -> None:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    _seed_backend(pg_engine)
    event.listen(pg_engine, "before_cursor_execute", record)
    try:
        assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 200
    finally:
        event.remove(pg_engine, "before_cursor_execute", record)
    joined = " ".join(seen)
    assert "stat_language_shares" in joined
    assert "job_posting_facts" not in joined and "job_postings" not in joined and "job_observations" not in joined


def test_gh175_hang_hong_n_scanned_lon_hon_n_cua_o_la_loi_may_chu(pg_engine: Engine) -> None:
    _seed_backend(pg_engine, scanned=60)  # 60 > n = 52
    assert _client(pg_engine).get(PATH, params={"role": "backend"}).status_code == 500


def test_ad17_gh175_n_entry_la_n_cua_o_entry_con_n_la_so_tin_da_doc(pg_engine: Engine) -> None:
    """Đợt review fixes 2026-12-07: 52 tin entry, chỉ đọc 20 thì response ghi cả hai số."""
    _seed_backend(pg_engine, scanned=20)
    data = _client(pg_engine).get(PATH, params={"role": "backend"}).json()["data"]
    assert (data["status"], data["n"], data["n_entry"]) == ("not_enough_data", 20, 52)


def test_ad17_gh175_snapshot_ngoai_ngu_cu_hon_skill_rates_thi_meta_ghi_ngay_cua_ngoai_ngu(pg_engine: Engine) -> None:
    """Đợt review fixes 2026-12-07 (quyết định ở spec.md): ngày trong `meta` là ngày snapshot của số ngoại ngữ, không phải của skill-rates."""
    _seed_backend(pg_engine)
    _snapshot(pg_engine, "2026-11-20")
    _cell(pg_engine, "backend", 70, "2026-11-20")
    data = _client(pg_engine).get(PATH, params={"role": "backend"}).json()
    assert data["meta"]["snapshot_date"] == S and data["data"]["n_entry"] == 52
