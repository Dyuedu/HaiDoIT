"""AD-4, AD-7 — migration 0017 (#185): bảng `stat_skill_pairs`."""

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from tests.conftest import alembic_config

REVISION = "0017_haido_skill_pairs"


def _columns(engine: Engine) -> dict[str, tuple[str, str]]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
                "WHERE table_schema = 'haido' AND table_name = 'stat_skill_pairs'"
            )
        )
        return {r[0]: (r[1], r[2]) for r in rows}


def _snapshot(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))


def _row(engine: Engine, a: str, b: str, both: int, scanned: int) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_skill_pairs (snapshot_id, role, skill_a, skill_b, n_both, n_scanned, vocab_version) "
                "VALUES ('2026-11-03', 'backend', :a, :b, :n, :s, 'v')"
            ),
            {"a": a, "b": b, "n": both, "s": scanned},
        )


def test_ad25_gh117_migration_0017_noi_tiep_0016_va_la_head_duy_nhat() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert len(script.get_heads()) == 1  # head mới hơn của issue sau (0018, #125) nối tiếp 0017
    revision = script.get_revision(REVISION)
    assert revision is not None and revision.down_revision == "0016_merge_user_data_language"


def test_ad4_gh117_bang_stat_skill_pairs_co_du_cot(pg_engine: Engine) -> None:
    assert _columns(pg_engine) == {
        "snapshot_id": ("date", "NO"),
        "role": ("text", "NO"),
        "skill_a": ("text", "NO"),
        "skill_b": ("text", "NO"),
        "n_both": ("integer", "NO"),
        "n_scanned": ("integer", "NO"),
        "vocab_version": ("text", "NO"),
    }


def test_ad4_gh117_check_chan_hang_sai(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _row(pg_engine, "java", "sql", 3, 5)  # đúng
    _row(pg_engine, "ab_testing", "abap", 3, 5)  # đúng theo điểm mã ('_' trước 'a'), dù locale của DB có thể xếp ngược
    for bad in (("sql", "java", 1, 5), ("abap", "ab_testing", 1, 5), ("java", "java", 1, 5), ("git", "java", 0, 5), ("git", "sql", 6, 5)):
        with pytest.raises(IntegrityError):
            _row(pg_engine, *bad)
    with pytest.raises(IntegrityError):
        _row(pg_engine, "java", "sql", 1, 5)  # trùng khóa


def test_ad25_gh117_ha_cap_0017_bo_bang_va_nang_cap_lai_duoc(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0016_merge_user_data_language")
    assert _columns(pg_engine) == {}
    command.upgrade(alembic_config(), "head")
    assert "n_both" in _columns(pg_engine)
