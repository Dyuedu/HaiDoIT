"""FR-20, FR-22, AD-7, AD-17 — lộ trình học thật (#216): vai trò có trong file nội dung là `ready`, tỷ lệ bằng `skill-rates` (DEC-14, #371).

Nội dung (chủ đề, đồ thị, lời dẫn) ở `haido_api/content/learning_path.json`; vai trò không có trong file là `not_ready`.
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, event

from haido_api.fake_market import FakeMarket
from haido_api.main import create_app
from haido_api.stat_market import StatMarket
from haido_api.stat_path import PATH_FILE, RolePath, load_paths
from haido_core.config import load_rules
from tests.api.test_fr19_skill_rates_stat import _cell, _snapshot
from tests.steps.conftest import S

RULES = load_rules()
CONTENT = load_paths()
ALL_BACKEND = dict.fromkeys(CONTENT["backend"].nodes, 30)


@pytest.fixture
def statements(pg_engine: Engine) -> Iterator[list[str]]:
    seen: list[str] = []

    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        seen.append(statement)

    event.listen(pg_engine, "before_cursor_execute", record)
    yield seen
    event.remove(pg_engine, "before_cursor_execute", record)


def _client(engine: Engine, paths: dict[str, RolePath]) -> TestClient:
    fake = FakeMarket()
    stat = StatMarket(engine_factory=lambda: engine, rules=RULES, paths=paths)
    app = create_app(
        {"city_shares": fake, "skill_rates": stat, "newcomer_roles": fake, "learning_path": stat, "skill_roles": fake, "posting_check": fake, "city_detail": fake}
    )
    return TestClient(app, raise_server_exceptions=False)


def _call(client: TestClient, role: str = "backend", level: str = "entry", **extra: str):
    return client.get("/api/v1/learning-path", params={"role": role, "level": level} | extra)


def _ok(client: TestClient, role: str = "backend", level: str = "entry", **extra: str) -> dict[str, Any]:
    resp = _call(client, role, level, **extra)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _good(engine: Engine) -> None:
    _snapshot(engine)
    _cell(engine, "backend", "entry", 80, 60, ALL_BACKEND | {"java": 36, "sql": 12})
    _cell(engine, "backend", "all", 500, 400, dict.fromkeys(ALL_BACKEND, 200))


# ---------------------------------------------------------------- vai trò không có nội dung


def test_fr22_ac2_vai_tro_khong_co_noi_dung_hay_khong_co_tin_van_la_not_ready(pg_engine: Engine) -> None:
    _good(pg_engine)
    body = _ok(_client(pg_engine, CONTENT), role="frontend")
    assert body["data"]["status"] == "not_ready"
    assert body["meta"]["cells"]["vn.frontend.entry"]["n"] == 0


def test_fr22_ac2_mac_dinh_dung_noi_dung_cua_repo(pg_engine: Engine) -> None:
    _good(pg_engine)
    fake = FakeMarket()
    stat = StatMarket(engine_factory=lambda: pg_engine, rules=RULES)
    app = create_app(
        {"city_shares": fake, "skill_rates": stat, "newcomer_roles": fake, "learning_path": stat, "skill_roles": fake, "posting_check": fake, "city_detail": fake}
    )
    assert _ok(TestClient(app))["data"]["status"] == "ready"


@pytest.mark.parametrize("role", ["khong_co", "all"])
def test_ad17_vai_tro_la_la_404_kem_ngay(pg_engine: Engine, role: str) -> None:
    _good(pg_engine)
    resp = _call(_client(pg_engine, CONTENT), role=role)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "unknown_cell" and resp.json()["error"]["snapshot_date"] == S


def test_ad17_chua_co_snapshot_la_404_khong_ngay(pg_engine: Engine) -> None:
    resp = _call(_client(pg_engine, CONTENT))
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "unknown_cell" and resp.json()["error"]["snapshot_date"] is None


# ---------------------------------------------------------------- vai trò có nội dung


@pytest.mark.parametrize("level", ["entry", "junior", "all"])
@pytest.mark.parametrize("role", sorted(CONTENT))
def test_gh371_moi_vai_tro_co_noi_dung_la_ready_o_nhieu_cap(pg_engine: Engine, role: str, level: str) -> None:
    # Cả ba cấp đều có ô đủ số cho mọi nút (cấp `junior` đọc ô `entry` theo nhóm cấp); phải là `ready`, không 404 hay 500.
    _snapshot(pg_engine)
    for seeded in ("entry", "junior", "all"):
        _cell(pg_engine, role, seeded, 80, 60, dict.fromkeys(CONTENT[role].nodes, 30))
    resp = _call(_client(pg_engine, CONTENT), role, level)
    assert resp.status_code == 200, resp.text
    data = resp.json()["data"]
    assert data["status"] == "ready" and data["path_size"] == len(CONTENT[role].nodes)
    assert data["cell_id"] == (f"vn.{role}" if level == "all" else f"vn.{role}.{level}")


def test_fr22_ac1_co_noi_dung_thi_ready_va_ty_le_bang_skill_rates_cung_snapshot(pg_engine: Engine) -> None:
    _good(pg_engine)
    client = _client(pg_engine, CONTENT)
    body = _ok(client)
    rates = client.get("/api/v1/skill-rates", params={"role": "backend", "level": "entry"}).json()
    assert body["data"]["status"] == "ready"
    assert body["data"]["cell_id"] == rates["data"]["cell_id"] == "vn.backend.entry"
    assert body["meta"]["snapshot_date"] == rates["meta"]["snapshot_date"] == S
    assert body["meta"]["coverage_notes"] == rates["meta"]["coverage_notes"], "không có lưu ý thêm so với skill-rates"
    got = {k["skill"]: (k["rate"], k["group"]) for st in body["data"]["stages"] for k in st["skills"]}
    assert got == {r["skill"]: (r["rate"], r["group"]) for r in rates["data"]["rows"]}


def test_fr22_ac1_cot_loi_truoc_thuong_gap_trong_chang(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _cell(pg_engine, "backend", "entry", 80, 60, dict.fromkeys(ALL_BACKEND, 12) | {"python": 40, "jira": 30})
    for stage in _ok(_client(pg_engine, CONTENT))["data"]["stages"]:
        groups = [k["group"] for k in stage["skills"]]
        assert groups == sorted(groups, key=["core", "common", "company_specific"].index)


def test_ad7_chi_doc_bang_stat_va_snapshots(pg_engine: Engine, statements: list[str]) -> None:
    _good(pg_engine)
    statements.clear()
    _ok(_client(pg_engine, CONTENT))
    assert statements
    for sql in statements:
        assert "haido.job_" not in sql and "GROUP BY" not in sql.upper() and "COUNT(" not in sql.upper()


# ---------------------------------------------------------------- nội dung


def _raw() -> dict[str, Any]:
    return json.loads(PATH_FILE.read_text(encoding="utf-8"))


def _load(tmp_path: Path, raw: dict[str, Any]) -> dict[str, RolePath]:
    file = tmp_path / "p.json"
    file.write_text(json.dumps(raw), encoding="utf-8")
    return load_paths(file)


def test_gh371_do_thi_hong_la_loi_luc_nap(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["requires"] = ["khong_co"]
    with pytest.raises(ValueError, match="khong_co"):
        _load(tmp_path, raw)
