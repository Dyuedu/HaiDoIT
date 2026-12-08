"""AD-4, AD-11 — migration 0012 (#176, #177): `job_posting_facts.languages` và bảng `stat_language_shares`."""

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from tests.conftest import alembic_config

REVISION = "0012_haido_language_shares"


def _columns(engine: Engine, table: str) -> dict[str, tuple[str, str]]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type, is_nullable FROM information_schema.columns "
                "WHERE table_schema = 'haido' AND table_name = :t"
            ),
            {"t": table},
        )
        return {r[0]: (r[1], r[2]) for r in rows}


def test_gh115_migration_0012_noi_tiep_0011_va_la_head_duy_nhat() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_heads() == ["0018_haido_posting_distributions"]
    revision = script.get_revision(REVISION)
    assert revision is not None and revision.down_revision == "0011_haido_work_model"


def test_gh176_cot_languages_la_jsonb_cho_null(pg_engine: Engine) -> None:
    assert _columns(pg_engine, "job_posting_facts")["languages"] == ("jsonb", "YES")


def test_gh177_bang_stat_language_shares_co_du_cot(pg_engine: Engine) -> None:
    cols = _columns(pg_engine, "stat_language_shares")
    assert cols == {
        "snapshot_id": ("date", "NO"),
        "role": ("text", "NO"),
        "language": ("text", "NO"),
        "n_required": ("integer", "NO"),
        "n_plus": ("integer", "NO"),
        "n_scanned": ("integer", "NO"),
        "config_version": ("text", "NO"),
    }


def _snapshot(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))


def _row(engine: Engine, required: int, plus: int, scanned: int, language: str = "english") -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO haido.stat_language_shares (snapshot_id, role, language, n_required, n_plus, n_scanned, config_version) "
                "VALUES ('2026-11-03', 'backend', :l, :r, :p, :s, 'v')"
            ),
            {"l": language, "r": required, "p": plus, "s": scanned},
        )


def test_gh177_check_chan_so_dem_sai(pg_engine: Engine) -> None:
    _snapshot(pg_engine)
    _row(pg_engine, 3, 2, 5)  # đúng: bắt buộc + điểm cộng đúng bằng mẫu
    for bad in ((4, 2, 5), (-1, 0, 5), (0, -1, 5)):
        with pytest.raises(IntegrityError):
            _row(pg_engine, *bad, language="japanese")
    with pytest.raises(IntegrityError):
        _row(pg_engine, 0, 0, 5, language="klingon")  # ngôn ngữ ngoài danh sách đóng
    with pytest.raises(IntegrityError):
        _row(pg_engine, 1, 1, 5)  # trùng khóa (snapshot, role, language)


def test_gh176_hang_co_san_truoc_0012_giu_languages_null(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0011_haido_work_model")
    with pg_engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))
        conn.execute(text("INSERT INTO haido.job_postings (source, source_url) VALUES ('itviec', 'u1')"))
        conn.execute(
            text("INSERT INTO haido.job_posting_facts (posting_id, snapshot_id, title) SELECT id, '2026-11-03', 't' FROM haido.job_postings")
        )
    command.upgrade(alembic_config(), "head")
    with pg_engine.connect() as conn:
        assert conn.execute(text("SELECT languages FROM haido.job_posting_facts")).scalar_one() is None


def test_gh115_ha_cap_0012_bo_bang_va_cot_va_nang_cap_lai_duoc(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0011_haido_work_model")
    assert "languages" not in _columns(pg_engine, "job_posting_facts")
    assert _columns(pg_engine, "stat_language_shares") == {}
    command.upgrade(alembic_config(), "head")
    assert "languages" in _columns(pg_engine, "job_posting_facts")
    assert "n_scanned" in _columns(pg_engine, "stat_language_shares")
