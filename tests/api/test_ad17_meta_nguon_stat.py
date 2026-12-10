"""AD-17, AD-7 — #103: response chứa số luôn có `meta`, kể cả khi mọi route đọc nguồn `stat`.

`test_ad17_routes.py` đã duyệt mọi route dưới `/api/v1` với nguồn giả. Ở đây cùng danh sách route đó chạy với nguồn
`stat` trên một snapshot dựng bằng hàng `stat_*`: mọi route trả `{data, meta}`. Chưa có snapshot nào
thì mọi route trả lỗi chuẩn, không có `data` và không có số.
"""

from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_api.stat_path import load_paths
from haido_core.config import load_rules
from tests.api.test_ad17_routes import SAMPLE_QUERY
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot
from tests.steps.conftest import S

RULES = load_rules()
REAL = {
    "/api/v1/city-shares",
    "/api/v1/skill-rates",
    "/api/v1/newcomer-roles",
    "/api/v1/skill-roles",
    "/api/v1/learning-path",  # #216: `not_ready` khi vai trò chưa có trong file nội dung vẫn đủ `meta`
    "/api/v1/city-detail",  # #181: chi tiết một thành phố, đọc stat_cells
    "/api/v1/market-overview",  # #328: đọc cùng nguồn với newcomer-roles
    "/api/v1/posting-check",  # #234: `skill_rates` của cùng ô qua build_match
    "/api/v1/language-shares",  # #175: đọc stat_language_shares, cùng nguồn với skill-rates
    "/api/v1/skill-pairs",  # #184: đọc stat_skill_pairs, cùng nguồn với skill-rates
    "/api/v1/level-ladder",  # #188: đọc stat_cells và stat_skill_rates của cùng snapshot với skill-rates
}
NOT_READY_ROLE = next(role for role in sorted(RULES.roles) if role not in load_paths())  # vai trò chưa có nội dung lộ trình


def _stat_client(engine: Engine) -> TestClient:
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES)
    app = create_app({op: stat for op in ("city_shares", "skill_rates", "newcomer_roles", "learning_path", "skill_roles", "posting_check", "city_detail")})
    return TestClient(app, raise_server_exceptions=False)


def _seed(engine: Engine) -> None:
    _snapshot(engine)
    paths = load_paths()
    entry = {role: dict.fromkeys(content.nodes, 30) for role, content in paths.items()}
    all_levels = {role: dict.fromkeys(content.nodes, 100) for role, content in paths.items()}
    for role in {"ai_ml", NOT_READY_ROLE}:
        entry.setdefault(role, {}).update(python=40, sql=10)
        all_levels.setdefault(role, {}).update(python=200, sql=60)
    for role, counts in entry.items():
        _cell(engine, role, "entry", 80, 60, counts)
        _cell(engine, role, "all", 300, 250, all_levels[role], mix={"junior": 300})  # #188: `level-ladder` đọc cơ cấu cấp của ô mọi cấp; ô junior của backend đã quét 60
    _cell(engine, "backend", "junior", 80, 60, {"java": 36, "sql": 12})  # #234: posting-check
    _cell(engine, "all", "all", 5000, 4000, {"python": 2000, "sql": 900})  # mọi vai trò, mọi cấp: `mentioned` của skill-roles
    _cell(engine, "ai_ml", "all", 100, 0, {}, scope="ha_noi")
    _cell(engine, "ai_ml", "entry", 30, 0, {}, scope="ha_noi")
    _cell(engine, "all", "all", 100, 0, {}, scope="ha_noi")  # #181: ô thành phố × mọi vai trò
    _cell(engine, "all", "entry", 30, 0, {}, scope="ha_noi")
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_language_shares (snapshot_id, role, language, n_required, n_plus, n_scanned, config_version) "
                "VALUES (:d, 'backend', 'english', 20, 10, 60, 'v'), (:d, 'backend', 'japanese', 2, 3, 60, 'v')"
            ),
            {"d": S},
        )  # #175: ô entry của backend có n = 80 (vòng lặp load_paths ở trên)
        conn.execute(
            text(
                "INSERT INTO haido.stat_skill_pairs (snapshot_id, role, skill_a, skill_b, n_both, n_scanned, vocab_version) "
                "VALUES (:d, 'backend', 'java', 'sql', 20, 60, 'v')"
            ),
            {"d": S},
        )  # #184: cùng ô entry của backend
        conn.execute(
            text(
                "INSERT INTO haido.stat_city_shares (snapshot_id, role, seniority, years, city, share) "
                "VALUES (:d, 'ai_ml', 'all', 'any', 'ha_noi', 1.0), (:d, 'ai_ml', 'entry', 'any', 'ha_noi', 1.0)"
            ),
            {"d": S},
        )


def _mark_distributions(engine: Engine, *, insert: bool) -> None:
    with engine.begin() as conn:
        if insert:
            conn.execute(
                text(
                    "INSERT INTO haido.stat_posting_distributions (snapshot_id, role, branch, seniority, years, scope, measure, value, n) "
                    "VALUES (:d, 'ai_ml', 'all', 'all', 'any', 'ha_noi', 'experience_years', 1, 1)"
                ),
                {"d": S},
            )
        else:
            conn.execute(text("DELETE FROM haido.stat_posting_distributions WHERE snapshot_id = :d"), {"d": S})


def test_ad17_103_moi_route_co_so_nguon_stat_tra_data_va_meta(pg_engine: Engine) -> None:
    _seed(pg_engine)
    client = _stat_client(pg_engine)
    for path in sorted(REAL):
        params = SAMPLE_QUERY[path] | ({"role": NOT_READY_ROLE} if path == "/api/v1/learning-path" else {})  # vai trò có nội dung là `ready`: cần ô đủ số (#371)
        if path == "/api/v1/level-ladder":
            _mark_distributions(pg_engine, insert=True)  # #191: không có hàng phân bố nào là 404; hàng này chỉ sống trong lúc gọi ladder
        resp = client.get(path, params=params)
        if path == "/api/v1/level-ladder":
            _mark_distributions(pg_engine, insert=False)  # posting-check đọc cả bảng này và đòi tổng khớp ô, nên gỡ ngay
        assert resp.status_code == 200, (path, resp.text)
        body = resp.json()
        assert set(body) == {"data", "meta"}, path
        assert body["meta"]["snapshot_date"] == S and body["meta"]["cells"], path


def test_ad17_371_lo_trinh_ready_cung_co_data_va_meta(pg_engine: Engine) -> None:
    _seed(pg_engine)
    client = _stat_client(pg_engine)
    for role in load_paths():
        body = client.get("/api/v1/learning-path", params={"role": role, "level": "entry"}).json()
        assert body["data"]["status"] == "ready", role
        assert body["meta"]["snapshot_date"] == S and f"vn.{role}.entry" in body["meta"]["cells"], role


def test_ad17_103_moi_route_deu_co_so_that() -> None:
    assert set(SAMPLE_QUERY) == REAL


def test_ad17_103_chua_co_snapshot_thi_moi_route_tra_loi_chuan_khong_co_data(pg_engine: Engine) -> None:
    client = _stat_client(pg_engine)
    for path in sorted(SAMPLE_QUERY):
        resp = client.get(path, params=SAMPLE_QUERY[path])
        assert resp.status_code == 404, (path, resp.text)
        body = resp.json()
        assert set(body) == {"error"}, path
        assert body["error"]["code"] == "unknown_cell", path
