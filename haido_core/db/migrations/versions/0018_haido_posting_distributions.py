"""Phân bố số năm, số kỹ năng, lương của ô cho mục `market` của `posting-check` (#125, #240, #241).

Revision ID: 0018_haido_posting_distributions
Revises: 0017_haido_skill_pairs
Create Date: 2026-12-08 21:00:00

`stat_posting_distributions`: mỗi (ô, thước đo, giá trị) một hàng, thưa (chỉ giá trị có ít nhất một cụm). Khóa ô là khóa chính
của `stat_cells` và là khóa ngoại tới nó (như `stat_skill_rates`, 0009). `measure` là khóa của `n_by_measure`:
`experience_years` (số năm tối thiểu), `skill_count` (số kỹ năng nhận diện của cụm đã quét; tổng bằng `n_scanned` của ô) và
`salary` (VND một tháng; chưa có hàng vì kho chưa lưu lương của tin). `n`: số cụm. CHECK: thước đo đóng, `value >= 0`, `n >= 1`.
Bảng do `aggregate` ghi cùng transaction với `stat_cells`; API chỉ đọc (AD-7). Hạ cấp bỏ bảng.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0018_haido_posting_distributions"
down_revision: str | Sequence[str] | None = "0017_haido_skill_pairs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "haido"
CELL = ["snapshot_id", "role", "branch", "seniority", "years", "scope"]


def upgrade() -> None:
    op.create_table(
        "stat_posting_distributions",
        *(sa.Column(name, sa.Date() if name == "snapshot_id" else sa.Text(), nullable=False) for name in CELL),
        sa.Column("measure", sa.Text(), nullable=False),
        sa.Column("value", sa.Float(precision=53), nullable=False),
        sa.Column("n", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint(*CELL, "measure", "value"),
        sa.ForeignKeyConstraint(CELL, [f"{SCHEMA}.stat_cells.{c}" for c in CELL], name="fk_stat_posting_distributions_cell"),
        sa.CheckConstraint(
            "measure IN ('experience_years', 'skill_count', 'salary')", name="ck_stat_posting_distributions_measure"
        ),
        sa.CheckConstraint("value >= 0", name="ck_stat_posting_distributions_value"),
        sa.CheckConstraint("n >= 1", name="ck_stat_posting_distributions_sparse"),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("stat_posting_distributions", schema=SCHEMA)
