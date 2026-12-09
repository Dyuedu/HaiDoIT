"""AD-4, AD-7, AD-25 — migration 0018 (#125, #240, #241): bảng `stat_posting_distributions`."""

import json

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from haido_core.db import tables
from tests.conftest import alembic_config

REVISION = "0018_haido_posting_distributions"
TABLE = "stat_posting_distributions"


def _columns(engine: Engine) -> dict[str, tuple[str, str]]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
                "WHERE table_schema = 'haido' AND table_name = :t"
            ),
            {"t": TABLE},
        )
        return {r[0]: (r[1], r[2]) for r in rows}


def _cell(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))
        conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, years_unstated, "
                "config_version) VALUES ('2026-11-03', 'backend', 'all', 'junior', 'any', 'vn', 40, CAST(:mix AS jsonb), 0, 'v')"
            ),
            {"mix": json.dumps({"junior": 40})},
        )


def _row(engine: Engine, measure: str, value: float, n: int, *, role: str = "backend") -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_posting_distributions (snapshot_id, role, branch, seniority, years, scope, measure, value, n) "
                "VALUES ('2026-11-03', :r, 'all', 'junior', 'any', 'vn', :m, :v, :n)"
            ),
            {"r": role, "m": measure, "v": value, "n": n},
        )


def test_ad25_gh125_migration_0018_noi_tiep_0017_va_la_head_duy_nhat() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_heads() == ["0019_haido_fact_salary"]
    revision = script.get_revision(REVISION)
    assert revision is not None and revision.down_revision == "0017_haido_skill_pairs"


def test_ad4_gh125_bang_co_du_cot_va_khop_tables_py(pg_engine: Engine) -> None:
    assert _columns(pg_engine) == {
        "snapshot_id": ("date", "NO"),
        "role": ("text", "NO"),
        "branch": ("text", "NO"),
        "seniority": ("text", "NO"),
        "years": ("text", "NO"),
        "scope": ("text", "NO"),
        "measure": ("text", "NO"),
        "value": ("double precision", "NO"),
        "n": ("integer", "NO"),
    }
    assert set(tables.stat_posting_distributions.c.keys()) == set(_columns(pg_engine))


def test_ad4_gh125_check_va_khoa_ngoai_chan_hang_sai(pg_engine: Engine) -> None:
    _cell(pg_engine)
    _row(pg_engine, "experience_years", 1.0, 10)
    _row(pg_engine, "skill_count", 0.0, 3)  # đã quét mà không thấy mã nào: số kỹ năng 0 là giá trị hợp lệ
    _row(pg_engine, "salary", 15_000_000.0, 2)
    for bad in (("years", 1.0, 1), ("experience_years", -1.0, 1), ("skill_count", 2.0, 0)):
        with pytest.raises(IntegrityError):
            _row(pg_engine, *bad)
    with pytest.raises(IntegrityError):
        _row(pg_engine, "experience_years", 1.0, 4)  # trùng khóa
    with pytest.raises(IntegrityError):
        _row(pg_engine, "experience_years", 2.0, 1, role="qa")  # ô không có trong stat_cells


def test_ad25_gh125_ha_cap_0018_bo_bang_va_nang_cap_lai_duoc(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0017_haido_skill_pairs")
    assert _columns(pg_engine) == {}
    command.upgrade(alembic_config(), "head")
    assert "measure" in _columns(pg_engine)
