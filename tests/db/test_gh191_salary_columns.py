"""AD-4, AD-11 — migration 0019 (#191, DEC-10 #136): `job_posting_facts.salary_vnd_month` và `salary_version`; không cột chữ lương."""

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text

from tests.conftest import alembic_config

REVISION = "0019_haido_fact_salary"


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


def test_ad4_gh191_migration_0019_noi_tiep_0018_va_la_head_duy_nhat() -> None:
    script = ScriptDirectory.from_config(alembic_config())
    assert script.get_heads() == [REVISION]
    revision = script.get_revision(REVISION)
    assert revision is not None and revision.down_revision == "0018_haido_posting_distributions"


def test_ad4_gh191_hai_cot_luong_cho_null(pg_engine: Engine) -> None:
    cols = _columns(pg_engine, "job_posting_facts")
    assert cols["salary_vnd_month"] == ("integer", "YES")
    assert cols["salary_version"] == ("text", "YES")


def test_ad11_gh191_kho_khong_co_cot_chu_luong(pg_engine: Engine) -> None:
    cols = _columns(pg_engine, "job_posting_facts")
    assert not [c for c in cols if "salary" in c and c not in {"salary_vnd_month", "salary_version"}]  # chỉ số đã giải và phiên bản


def test_ad4_gh191_ha_cap_bo_hai_cot(pg_engine: Engine) -> None:
    command.downgrade(alembic_config(), "0018_haido_posting_distributions")
    cols = _columns(pg_engine, "job_posting_facts")
    assert "salary_vnd_month" not in cols and "salary_version" not in cols
    assert "languages" in cols
