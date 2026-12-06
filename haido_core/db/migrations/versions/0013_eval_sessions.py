"""Phiên và sự kiện thử nghiệm ẩn danh (#127, #253)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY

revision = "0013_eval_sessions"
down_revision = "0012_removal_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "eval_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("group_code", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("guessed_skills", ARRAY(sa.Text()), nullable=False),
        sa.Column("clarity_before", sa.SmallInteger(), nullable=False),
        sa.Column("device", sa.Text(), nullable=False),
        sa.Column("fixture", sa.Text(), nullable=False),
        sa.Column("flipped", sa.Boolean(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("clarity_after", sa.SmallInteger()),
        sa.Column("will_act", sa.Boolean()),
        sa.Column("rating_haido", sa.SmallInteger()),
        sa.Column("rating_baseline", sa.SmallInteger()),
        sa.Column("preferred", sa.Text()),
        schema="haido",
    )
    op.create_table(
        "eval_events",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("session_id", sa.Uuid(), sa.ForeignKey("haido.eval_sessions.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("skill", sa.Text(), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        schema="haido",
    )
    op.create_index("eval_events_session_idx", "eval_events", ["session_id", "id"], schema="haido")


def downgrade() -> None:
    op.drop_table("eval_events", schema="haido")
    op.drop_table("eval_sessions", schema="haido")
