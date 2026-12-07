"""#164 — migration 0011: `job_posting_facts.work_model` và bốn cột đếm của `stat_cells`, có CHECK: hoặc cả bốn NULL (chưa đo) hoặc cả bốn có và cộng bằng n."""

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from tests.conftest import alembic_config

COUNT_COLUMNS = {"remote_n", "hybrid_n", "onsite_n", "unstated_n"}


def _columns(engine: Engine, table: str) -> dict[str, tuple[str, str, str | None]]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns "
                "WHERE table_schema = 'haido' AND table_name = :t"
            ),
            {"t": table},
        )
        return {r[0]: (r[1], r[2], r[3]) for r in rows}


def test_gh164_migration_0011_noi_tiep_0010_va_la_head_duy_nhat() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_heads() == ["0012_haido_language_shares"]  # #176 nối 0012
    revision = script.get_revision("0011_haido_work_model")
    assert revision is not None and revision.down_revision == "0010_haido_snapshot_theta"


def test_gh164_cot_moi(pg_engine: Engine) -> None:
    assert _columns(pg_engine, "job_posting_facts")["work_model"][:2] == ("text", "YES")
    cells = _columns(pg_engine, "stat_cells")
    for name in COUNT_COLUMNS:
        assert cells[name] == ("integer", "YES", None), name  # số nguyên thường, cho NULL, không mặc định, không cột sinh


def _insert(engine: Engine, n: int, counts: tuple[int | None, ...] | None) -> tuple[int | None, ...]:
    """Chèn một ô; `counts` None là bỏ qua cả bốn cột (như người ghi cũ)."""
    cols = "" if counts is None else ", remote_n, hybrid_n, onsite_n, unstated_n"
    vals = "" if counts is None else ", :r, :h, :o, :u"
    params = {"n": n}
    if counts is not None:
        params |= dict(zip("rhou", counts, strict=True))
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))
        row = conn.execute(
            text(
                "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, seniority_mix, "
                f"years_unstated, config_version{cols}) "
                f"VALUES ('2026-11-03', 'all', 'all', 'all', 'any', 'vn', :n, '{{}}', 0, 'v'{vals}) "
                "RETURNING remote_n, hybrid_n, onsite_n, unstated_n"
            ),
            params,
        ).one()
        return tuple(row)


def test_gh164_hang_cu_khong_ghi_bon_so_la_null_chua_do(pg_engine: Engine) -> None:
    assert _insert(pg_engine, 7, None) == (None, None, None, None)  # không bị ép thành unstated


def test_gh164_bon_so_day_du_cong_bang_n(pg_engine: Engine) -> None:
    counts = _insert(pg_engine, 10, (1, 2, 3, 4))
    assert counts == (1, 2, 3, 4)


def test_gh164_ban_dem_bang_khong_voi_n_bang_khong(pg_engine: Engine) -> None:
    assert _insert(pg_engine, 0, (0, 0, 0, 0)) == (0, 0, 0, 0)


@pytest.mark.parametrize(
    "counts",
    [(1, None, None, None), (1, 2, 3, None), (None, 2, 3, 4), (1, 2, 3, 3), (5, 2, 1, 1), (-1, 2, 5, 4)],
)
def test_gh164_check_chan_null_mot_phan_tong_sai_va_so_am(pg_engine: Engine, counts: tuple[int | None, ...]) -> None:
    with pytest.raises(IntegrityError):
        _insert(pg_engine, 10, counts)


def test_gh164_ha_cap_0011_bo_cot_va_nang_cap_lai_duoc(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0010_haido_snapshot_theta")
    try:
        assert "work_model" not in _columns(pg_engine, "job_posting_facts")
        assert not COUNT_COLUMNS & _columns(pg_engine, "stat_cells").keys()
        with pg_engine.connect() as conn:
            left = conn.execute(
                text("SELECT count(*) FROM pg_constraint WHERE conname = 'stat_cells_work_model_sum'")
            ).scalar_one()
        assert left == 0
    finally:
        command.upgrade(alembic_config(), "head")
    assert "work_model" in _columns(pg_engine, "job_posting_facts")


def test_gh164_hang_co_san_truoc_0011_giu_null_sau_nang_cap(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0010_haido_snapshot_theta")
    try:
        with pg_engine.begin() as conn:
            conn.execute(text("INSERT INTO haido.snapshots (snapshot_id, status) VALUES ('2026-11-03', 'open')"))
            conn.execute(
                text(
                    "INSERT INTO haido.stat_cells (snapshot_id, role, branch, seniority, years, scope, n, "
                    "seniority_mix, years_unstated, config_version) "
                    "VALUES ('2026-11-03', 'all', 'all', 'all', 'any', 'vn', 9, '{}', 0, 'v')"
                )
            )
    finally:
        command.upgrade(alembic_config(), "head")
    with pg_engine.connect() as conn:
        row = conn.execute(text("SELECT remote_n, hybrid_n, onsite_n, unstated_n FROM haido.stat_cells")).one()
    assert tuple(row) == (None, None, None, None)
