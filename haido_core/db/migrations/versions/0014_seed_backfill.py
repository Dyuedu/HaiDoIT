"""Corpus seed là một snapshot riêng có provenance (#92)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0014_seed_backfill"
down_revision = "0013_eval_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "seed_backfill",
        sa.Column("name", sa.Text(), primary_key=True),
        sa.Column("snapshot_id", sa.Date(), nullable=False),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("provenance_default", sa.Text(), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("is_backfill", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("parsed_rows", sa.Integer(), nullable=False),
        sa.Column("vocab_version", sa.Text(), nullable=False),
        sa.CheckConstraint("is_backfill", name="seed_backfill_only"),
        schema="haido",
    )
    op.create_table(
        "seed_backfill_postings",
        sa.Column("batch", sa.Text(), sa.ForeignKey("haido.seed_backfill.name"), primary_key=True),
        sa.Column("source", sa.Text(), primary_key=True),
        sa.Column("source_url", sa.Text(), primary_key=True),
        sa.Column("text_provenance", sa.Text(), nullable=False),
        sa.Column("skill_codes", ARRAY(sa.Text()), nullable=False),
        sa.Column("times_seen", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint("times_seen = 1", name="seed_backfill_seen_once"),
        sa.CheckConstraint("text_provenance in ('raw','rewritten_en')", name="seed_backfill_provenance"),
        schema="haido",
    )


def downgrade() -> None:
    op.drop_table("seed_backfill_postings", schema="haido")
    op.drop_table("seed_backfill", schema="haido")
