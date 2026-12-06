"""Giữ chỗ ngân sách dùng chung cho các lần gọi Claude (#108)."""

import sqlalchemy as sa
from alembic import op

revision = "0015_extract_usage"
down_revision = "0014_seed_backfill"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "extract_usage",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("budget_day", sa.Date(), nullable=False),
        sa.Column("channel", sa.Text(), nullable=False),
        sa.Column("model_id", sa.Text(), nullable=False),
        sa.Column("prompt_version", sa.Text(), nullable=False),
        sa.Column("vocab_version", sa.Text(), nullable=False),
        sa.Column("input_price", sa.BigInteger(), nullable=False),
        sa.Column("output_price", sa.BigInteger(), nullable=False),
        sa.Column("cost", sa.BigInteger(), nullable=False),
        sa.Column("input_tokens", sa.Integer()),
        sa.Column("output_tokens", sa.Integer()),
        sa.CheckConstraint("cost >= 0", name="extract_usage_nonnegative"),
        schema="haido",
    )
    op.create_index("extract_usage_budget_day_idx", "extract_usage", ["budget_day"], schema="haido")


def downgrade() -> None:
    op.drop_table("extract_usage", schema="haido")
