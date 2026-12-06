"""Yêu cầu gỡ tin và dấu mốc được dùng lúc tổng hợp (#128)."""

import sqlalchemy as sa
from alembic import op

revision = "0012_removal_requests"
down_revision = "0011_haido_work_model"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "removal_requests",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_snapshot", sa.Date(), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("source", "source_url", name="removal_requests_source_url_key"),
        schema="haido",
    )
    op.add_column("snapshots", sa.Column("removals_through", sa.BigInteger()), schema="haido")


def downgrade() -> None:
    op.drop_column("snapshots", "removals_through", schema="haido")
    op.drop_table("removal_requests", schema="haido")
