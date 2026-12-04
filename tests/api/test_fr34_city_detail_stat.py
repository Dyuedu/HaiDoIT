"""FR-34, FR-33, AD-7, AD-17, NFR-8 — #181: `GET /api/v1/city-detail` đọc số thật từ `stat_cells` (Postgres thật).

Dựng thẳng hàng `stat_*`. Chỉ đọc theo khóa, không cộng lại bảng tin. Cùng snapshot với `city-shares` cho cùng cấp và số năm.
"""

import json
import math
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event, text

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_core.config import load_rules
from tests.steps.conftest import S

PATH = "/api/v1/city-detail"
RULES = load_rules()
OLDER = "2026-04-30"
Work = tuple[int, int, int, int] | None


@pytest.fixture
def statements(pg_engine: Engine) -> Iterator[list[str]]:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    event.listen(pg_engine, "before_cursor_execute", record)
    yield seen
    event.remove(pg_engine, "before_cursor_execute", record)


def _client(engine: Engine) -> TestClient:
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES)
    fake = FakeMarket()
    sources = {"skill_rates": fake, "newcomer_roles": fake, "learning_path": fake, "skill_roles": fake, "posting_check": fake}
    return TestClient(create_app({**sources, "city_shares": stat, "city_detail": stat}), raise_server_exceptions=False)


def _snapshot(engine: Engine, day: str = S, status: str = "published") -> None:
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES (:d, :s)"), {"d": day, "s": status})
        conn.execute(text("INSERT INTO haido.stat_sources (snapshot_id, source) VALUES (:d, 'itviec')"), {"d": day})


def _cell(
    engine: Engine, role: str, level: str, n: int, work: Work = None, *, scope: str = "ha_noi", years: str = "any", day: str = S
) -> None:
    r, h, o, u = work if work else (None, None, None, None)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, years_unstated,"
                " config_version, remote_n, hybrid_n, onsite_n, unstated_n) VALUES (:d, :r, 'all', :l, :y, :sc, :n,"
                " CAST(:mix AS jsonb), 0, 'v', :rm, :hy, :on, :un)"
            ),
            {"d": day, "r": role, "l": level, "y": years, "sc": scope, "n": n, "mix": json.dumps({"junior": n} if n else {}),
             "rm": r, "hy": h, "on": o, "un": u},
        )


def _shares(engine: Engine, role: str, level: str, years: str = "any", day: str = S) -> None:
    """Hàng `stat_city_shares` là thứ `_latest_readable` dùng để chọn snapshot, y như `city-shares`."""
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO haido.stat_city_shares (snapshot_id, role, seniority, years, city, share) VALUES (:d, :r, :l, :y, 'ha_noi', 1.0)"),
            {"d": day, "r": role, "l": level, "y": years},
        )


def _seed(engine: Engine, day: str = S) -> None:
    """Hà Nội, cấp entry: backend 140, frontend 90, ai_ml 45, qa 20 (dưới 30) = 295; mọi cấp 520."""
    _snapshot(engine, day)
    _shares(engine, "all", "all", day=day)
    _shares(engine, "all", "entry", day=day)
    _cell(engine, "all", "all", 520, (70, 150, 190, 110), day=day)
    _cell(engine, "all", "entry", 295, (40, 80, 110, 65), day=day)
    _cell(engine, "backend", "entry", 140, (20, 45, 55, 20), day=day)
    _cell(engine, "frontend", "entry", 90, (12, 20, 38, 20), day=day)
    _cell(engine, "ai_ml", "entry", 45, (5, 12, 18, 10), day=day)
    _cell(engine, "qa", "entry", 20, (1, 3, 8, 8), day=day)
    _cell(engine, "backend", "all", 240, (30, 80, 90, 40), day=day)


def _grow(engine: Engine, extra: int) -> None:
    """Thêm `extra` tin không ghi kiểu làm việc vào ô thành phố × mọi vai trò × entry, để một vai trò thêm vào vẫn cộng đủ."""
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE haido.stat_cells SET n = n + :x, unstated_n = unstated_n + :x WHERE role = 'all' AND seniority = 'entry' AND scope = 'ha_noi'"),
            {"x": extra},
        )


def _get(client: TestClient, **params: str) -> Any:
    return client.get(PATH, params=params)


def test_fr34_181_dung_response_tu_stat_cells(pg_engine: Engine) -> None:
    _seed(pg_engine)
    resp = _get(_client(pg_engine), city="ha_noi")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    data, meta = body["data"], body["meta"]
    assert (data["city"], data["level"], data["years"], data["role"]) == ("ha_noi", "entry", "any", None)
    assert data["total_cell_id"] == "ha_noi.all.entry"
    assert [r["role"] for r in data["roles"]] == ["backend", "frontend", "ai_ml", "qa"]
    assert data["roles"][0]["cell_id"] == "ha_noi.backend.entry"
    assert data["roles"][0]["share"]["value"] == pytest.approx(140 / 295)
    assert meta["snapshot_date"] == S and meta["sources"] == ["itviec"] and meta["sources_failed"] == []
    assert meta["thresholds"]["theta_version"] == "theta-1"
    assert meta["cells"]["ha_noi.backend.entry"]["n"] == 140
    assert meta["cells"]["ha_noi.backend.entry"]["seniority_mix"] == {"junior": 140}


def test_fr34_181_ac2_vai_tro_duoi_30_la_mau_nho_nhu_ban_do(pg_engine: Engine) -> None:
    _seed(pg_engine)
    rows = {r["role"]: r for r in _get(_client(pg_engine), city="ha_noi").json()["data"]["roles"]}
    assert rows["qa"]["share"]["display"] == "low_sample_shown" and rows["qa"]["share"]["value"] == pytest.approx(20 / 295)
    assert rows["ai_ml"]["share"]["display"] == "shown"


def test_fr34_181_thu_tu_n_giam_dan_roi_ma_vai_tro_khi_hoa(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _cell(pg_engine, "devops", "entry", 45)  # hòa n = 45 với ai_ml: "ai_ml" đứng trước "devops" theo mã
    _grow(pg_engine, 45)
    resp = _get(_client(pg_engine), city="ha_noi")
    assert [r["role"] for r in resp.json()["data"]["roles"]] == ["backend", "frontend", "ai_ml", "devops", "qa"]


def test_fr34_181_ac1_cung_snapshot_voi_ban_do_ke_ca_khi_snapshot_moi_thieu_hang_cua_cap(pg_engine: Engine) -> None:
    _seed(pg_engine, OLDER)  # có cấp entry
    _snapshot(pg_engine, S)  # mới hơn, chỉ có cấp `all`
    _shares(pg_engine, "all", "all")
    _cell(pg_engine, "all", "all", 999, (1, 1, 1, 996))
    _cell(pg_engine, "backend", "all", 999, (1, 1, 1, 996))
    for day, level, n in ((OLDER, "entry", 295), (OLDER, "all", 520), (S, "all", 999)):  # ô toàn quốc cho `city-shares`
        _cell(pg_engine, "all", level, n, scope="vn", day=day)
    client = _client(pg_engine)
    for level, day in (("entry", OLDER), ("all", S)):
        shares = client.get("/api/v1/city-shares", params={"role": "all", "level": level})
        detail = _get(client, city="ha_noi", level=level)
        assert shares.status_code == detail.status_code == 200, detail.text
        assert detail.json()["meta"]["snapshot_date"] == shares.json()["meta"]["snapshot_date"] == day


def test_fr34_181_snapshot_khong_doc_duoc_bi_bo_nhu_city_shares(pg_engine: Engine) -> None:
    _seed(pg_engine, OLDER)
    _seed(pg_engine, S)
    with pg_engine.begin() as conn:
        conn.execute(text("UPDATE haido.snapshots SET status = 'open' WHERE snapshot_id = :d"), {"d": S})
    assert _get(_client(pg_engine), city="ha_noi").json()["meta"]["snapshot_date"] == OLDER


def test_fr34_181_ty_le_nguoi_moi_tinh_tren_o_moi_cap_du_loc_entry(pg_engine: Engine) -> None:
    _seed(pg_engine)
    es = _get(_client(pg_engine), city="ha_noi", level="entry").json()["data"]["entry_share"]
    assert (es["entry_cell_id"], es["all_cell_id"]) == ("ha_noi.all.entry", "ha_noi.all")
    assert es["share"]["kind"] == "level_share" and es["share"]["cell_id"] == "ha_noi.all"
    assert es["share"]["value"] == pytest.approx(295 / 520) and es["share"]["display"] == "shown"


def test_fr34_181_ty_le_nguoi_moi_an_khi_tong_tin_cua_thanh_pho_duoi_30(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _shares(pg_engine, "all", "entry")
    _cell(pg_engine, "all", "all", 25, (0, 0, 0, 25))
    _cell(pg_engine, "all", "entry", 10, (0, 0, 0, 10))
    _cell(pg_engine, "backend", "entry", 10, (0, 0, 0, 10))
    es = _get(_client(pg_engine), city="ha_noi").json()["data"]["entry_share"]["share"]
    assert es["display"] == "null_data" and es["value"] is None


def test_fr34_181_kieu_lam_viec_cong_bang_1_khong_ghi_khong_la_onsite(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), city="ha_noi").json()
    wm = body["data"]["work_model"]
    assert wm["status"] == "measured" and wm["cell_id"] == "ha_noi.all.entry"
    vals = {k: wm[k]["value"] for k in ("remote", "hybrid", "onsite", "unstated")}
    assert vals == pytest.approx({"remote": 40 / 295, "hybrid": 80 / 295, "onsite": 110 / 295, "unstated": 65 / 295})
    assert math.isclose(sum(vals.values()), 1.0)
    assert wm["note"] == "unstated_not_onsite" and wm["mostly_unstated"] is False
    assert body["meta"]["cells"]["ha_noi.all.entry"]["n_by_measure"] == {"work_model_stated": 230}


def test_fr34_181_duoi_30_tin_co_ghi_kieu_lam_viec_thi_an_ba_so_giu_khong_ghi(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _cell(pg_engine, "mobile", "entry", 60, (3, 5, 10, 42))
    _grow(pg_engine, 60)
    body = _get(_client(pg_engine), city="ha_noi", role="mobile").json()
    wm = body["data"]["work_model"]
    assert [wm[k]["display"] for k in ("remote", "hybrid", "onsite")] == ["null_data"] * 3
    assert wm["unstated"]["value"] == pytest.approx(42 / 60) and wm["unstated"]["display"] == "shown"
    assert wm["note"] == "unstated_not_onsite" and wm["mostly_unstated"] is True
    cell = body["meta"]["cells"]["ha_noi.mobile.entry"]
    assert cell["n_by_measure"] == {"work_model_stated": 18} and cell["insufficient_by_measure"] == {"work_model_stated": True}


def test_fr34_181_cot_kieu_lam_viec_null_la_not_measured(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _shares(pg_engine, "all", "entry")
    _cell(pg_engine, "all", "all", 520)
    _cell(pg_engine, "all", "entry", 295)
    _cell(pg_engine, "backend", "entry", 295)
    wm = _get(_client(pg_engine), city="ha_noi").json()["data"]["work_model"]
    assert wm["status"] == "not_measured"
    assert all(wm[k] is None for k in ("remote", "hybrid", "onsite", "unstated", "note", "mostly_unstated"))


def test_fr34_181_loc_vai_tro_doi_o_kieu_lam_viec_va_giu_danh_sach_vai_tro(pg_engine: Engine) -> None:
    _seed(pg_engine)
    body = _get(_client(pg_engine), city="ha_noi", role="backend").json()
    data = body["data"]
    assert data["role"] == "backend" and data["work_model"]["cell_id"] == "ha_noi.backend.entry"
    assert data["work_model"]["hybrid"]["value"] == pytest.approx(45 / 140)
    assert len(data["roles"]) == 4


def test_fr34_181_moc_so_nam_doc_o_y_va_cap_all_cung_moc(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _shares(pg_engine, "all", "entry", "1")
    _cell(pg_engine, "all", "all", 200, (10, 20, 30, 140), years="1")
    _cell(pg_engine, "all", "entry", 100, (10, 20, 30, 40), years="1")
    _cell(pg_engine, "backend", "entry", 100, (10, 20, 30, 40), years="1")
    data = _get(_client(pg_engine), city="ha_noi", years="1").json()["data"]
    assert data["total_cell_id"] == "ha_noi.all.entry.y1" and data["entry_share"]["share"]["value"] == pytest.approx(0.5)


def test_fr34_181_loi(pg_engine: Engine) -> None:
    client = _client(pg_engine)
    resp = _get(client, city="ha_noi")  # chưa có snapshot nào
    assert resp.status_code == 404 and resp.json()["error"] == {
        "code": "unknown_cell", "message": resp.json()["error"]["message"], "snapshot_date": None,
    }
    _seed(pg_engine)
    for params in ({"city": "ha_noi", "role": "wizard"}, {"city": "atlantis"}, {"city": "ha_noi", "level": "boss"}, {"city": "ha_noi", "years": "4"}):
        assert _get(client, **params).status_code == 422
    resp = _get(client, city="da_nang")  # thành phố hợp lệ, không có ô
    assert resp.status_code == 404 and resp.json()["error"]["snapshot_date"] == S
    resp = _get(client, city="ha_noi", role="devops")  # vai trò hợp lệ, không tin nào ở thành phố
    assert resp.status_code == 404 and resp.json()["error"]["snapshot_date"] == S


def test_fr34_181_ad7_chi_doc_stat_va_snapshots_theo_khoa(pg_engine: Engine, statements: list[str]) -> None:
    _seed(pg_engine)
    client = _client(pg_engine)
    statements.clear()
    assert _get(client, city="ha_noi", role="backend").status_code == 200
    sql = " ".join(statements).lower()
    assert "haido.stat_cells" in sql
    for banned in ("job_", "count(", "sum(", "avg(", "group by"):
        assert banned not in sql, banned


# ---------------------------------------------------------------- đợt review 2026-12-03


def _partial(engine: Engine, role: str, level: str = "entry") -> None:
    """NULL một phần: CHECK `stat_cells_work_model_sum` (migration 0011) cấm ghi, nên bỏ CHECK để dựng dữ liệu hỏng."""
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE haido.stat_cells DROP CONSTRAINT stat_cells_work_model_sum"))
        conn.execute(
            text("UPDATE haido.stat_cells SET hybrid_n = NULL WHERE role = :r AND seniority = :l AND scope = 'ha_noi'"),
            {"r": role, "l": level},
        )


def test_fr34_181_null_mot_phan_o_o_kieu_lam_viec_dang_doc_la_500(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _partial(pg_engine, "backend")
    client = _client(pg_engine)
    assert _get(client, city="ha_noi", role="backend").status_code == 500
    assert _get(client, city="ha_noi").status_code == 200  # mọi vai trò đọc ô khác, không đụng ô hỏng


def test_fr34_181_null_mot_phan_o_o_vai_tro_khong_dung_khong_lam_hong_trang(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _partial(pg_engine, "qa")
    client = _client(pg_engine)
    assert _get(client, city="ha_noi").status_code == 200
    assert _get(client, city="ha_noi", role="backend").status_code == 200


def test_fr34_181_o_tong_do_ma_o_vai_tro_null_va_loc_vai_tro_la_not_measured(pg_engine: Engine) -> None:
    _seed(pg_engine)
    with pg_engine.begin() as conn:
        conn.execute(text("UPDATE haido.stat_cells SET remote_n = NULL, hybrid_n = NULL, onsite_n = NULL, unstated_n = NULL WHERE role = 'backend' AND seniority = 'entry'"))
    client = _client(pg_engine)
    assert _get(client, city="ha_noi").json()["data"]["work_model"]["status"] == "measured"
    wm = _get(client, city="ha_noi", role="backend").json()["data"]["work_model"]
    assert wm["status"] == "not_measured" and wm["cell_id"] == "ha_noi.backend.entry"


def test_fr34_181_snapshot_thieu_stat_sources_bi_bo_nhu_city_shares(pg_engine: Engine) -> None:
    _seed(pg_engine, OLDER)
    _seed(pg_engine, S)
    with pg_engine.begin() as conn:
        conn.execute(text("DELETE FROM haido.stat_sources WHERE snapshot_id = :d"), {"d": S})
    assert _get(_client(pg_engine), city="ha_noi").json()["meta"]["snapshot_date"] == OLDER


def test_fr34_181_snapshot_moi_co_o_thanh_pho_nhung_khong_co_stat_city_shares_thi_dung_snapshot_cu(pg_engine: Engine) -> None:
    _seed(pg_engine, OLDER)
    _snapshot(pg_engine, S)  # mới hơn: có ô thành phố ở entry nhưng không có hàng stat_city_shares
    _cell(pg_engine, "all", "all", 999, (1, 1, 1, 996))
    _cell(pg_engine, "all", "entry", 500, (1, 1, 1, 497))
    _cell(pg_engine, "backend", "entry", 500, (1, 1, 1, 497))
    for day, n in ((OLDER, 295), (S, 500)):
        _cell(pg_engine, "all", "entry", n, scope="vn", day=day)
    client = _client(pg_engine)
    shares = client.get("/api/v1/city-shares", params={"role": "all", "level": "entry"})
    detail = _get(client, city="ha_noi")
    assert shares.status_code == detail.status_code == 200, detail.text
    assert detail.json()["meta"]["snapshot_date"] == shares.json()["meta"]["snapshot_date"] == OLDER


def test_fr34_181_cung_cell_id_thi_display_bang_city_shares(pg_engine: Engine) -> None:
    _seed(pg_engine)
    _shares(pg_engine, "qa", "entry")
    _cell(pg_engine, "qa", "entry", 400, scope="vn")
    client = _client(pg_engine)
    shares = client.get("/api/v1/city-shares", params={"role": "qa", "level": "entry"}).json()["data"]["rows"]
    share_row = next(r for r in shares if r["city"] == "ha_noi")["share"]
    detail_row = next(r for r in _get(client, city="ha_noi").json()["data"]["roles"] if r["role"] == "qa")["share"]
    assert share_row["cell_id"] == detail_row["cell_id"] == "ha_noi.qa.entry"
    assert share_row["display"] == detail_row["display"] == "low_sample_shown"  # n = 20 < 30


def test_fr34_181_cap_all_thanh_pho_khong_co_o_entry_thi_ty_le_nguoi_moi_null_data_khong_500(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _shares(pg_engine, "all", "all")
    _cell(pg_engine, "all", "all", 200, (20, 30, 50, 100))
    _cell(pg_engine, "backend", "all", 200, (20, 30, 50, 100))
    resp = _get(_client(pg_engine), city="ha_noi", level="all")
    assert resp.status_code == 200, resp.text
    es = resp.json()["data"]["entry_share"]
    assert es["share"]["display"] == "null_data" and es["share"]["value"] is None
    assert es["entry_cell_id"] in resp.json()["meta"]["cells"]


def test_fr34_181_thieu_o_moi_cap_thi_ty_le_nguoi_moi_null_data_khong_500(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _shares(pg_engine, "all", "entry")
    _cell(pg_engine, "all", "entry", 295, (40, 80, 110, 65))
    _cell(pg_engine, "backend", "entry", 140, (20, 45, 55, 20))
    resp = _get(_client(pg_engine), city="ha_noi")
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["entry_share"]["share"]["display"] == "null_data"


def test_fr34_181_o_entry_nhieu_hon_o_moi_cap_van_la_500(pg_engine: Engine) -> None:
    _seed(pg_engine)
    with pg_engine.begin() as conn:
        conn.execute(text("UPDATE haido.stat_cells SET n = 100, remote_n = 25, hybrid_n = 25, onsite_n = 25, unstated_n = 25 WHERE role = 'all' AND seniority = 'all' AND scope = 'ha_noi'"))
    assert _get(_client(pg_engine), city="ha_noi").status_code == 500
