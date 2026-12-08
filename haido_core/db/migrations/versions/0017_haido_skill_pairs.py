"""Cặp kỹ năng cùng xuất hiện theo vai trò (#185, US-A8 #117).

Revision ID: 0017_haido_skill_pairs
Revises: 0016_merge_user_data_language
Create Date: 2026-12-08 09:00:00

`stat_skill_pairs`: mỗi (snapshot, vai trò, skill_a, skill_b) một hàng cho ô entry toàn quốc, số năm `any`; thưa (chỉ cặp có
`n_both >= 1`). `n_both`: số cụm đã quét có cả hai kỹ năng; `n_scanned`: số cụm đã quét của ô (mẫu số, bằng `n_scanned` của
`stat_skill_rates` ở cùng ô). Vai trò dưới ngưỡng mẫu không có hàng. CHECK: `skill_a < skill_b` theo thứ tự điểm mã (`COLLATE "C"`, như `sorted()` của Python; so theo locale của DB sẽ xếp `ab_testing` sau `abap`), `n_both >= 1`, `n_both <= n_scanned`.
Không có khóa ngoại tới `stat_cells` (như `stat_language_shares`); `aggregate` kiểm `n_scanned <= n` của ô entry. Hạ cấp bỏ bảng.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0017_haido_skill_pairs"
down_revision: str | Sequence[str] | None = "0016_merge_user_data_language"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "haido"


def upgrade() -> None:
    op.create_table(
        "stat_skill_pairs",
        sa.Column("snapshot_id", sa.Date(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("skill_a", sa.Text(), nullable=False),
        sa.Column("skill_b", sa.Text(), nullable=False),
        sa.Column("n_both", sa.Integer(), nullable=False),
        sa.Column("n_scanned", sa.Integer(), nullable=False),
        sa.Column("vocab_version", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("snapshot_id", "role", "skill_a", "skill_b"),
        sa.ForeignKeyConstraint(["snapshot_id"], [f"{SCHEMA}.snapshots.snapshot_id"], name="fk_stat_skill_pairs_snapshot"),
        sa.CheckConstraint('skill_a COLLATE "C" < skill_b COLLATE "C"', name="ck_stat_skill_pairs_order"),
        sa.CheckConstraint("n_both >= 1", name="ck_stat_skill_pairs_sparse"),
        sa.CheckConstraint("n_both <= n_scanned", name="ck_stat_skill_pairs_scanned"),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("stat_skill_pairs", schema=SCHEMA)
