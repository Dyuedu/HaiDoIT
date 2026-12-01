"""Kiểu làm việc của tin và của ô (#164).

Revision ID: 0011_haido_work_model
Revises: 0010_haido_snapshot_theta
Create Date: 2026-12-01 09:00:00

`job_posting_facts.work_model` (text, nullable): `remote`, `hybrid`, `onsite` hoặc `unstated`, gán ở bước `ingest` cùng
`classify_version`. NULL ở hàng cũ (chưa phân loại); `aggregate` đếm NULL là `unstated`.

`stat_cells.remote_n`, `hybrid_n`, `onsite_n`, `unstated_n` (integer, NULL được, không mặc định): số cụm của ô theo kiểu
làm việc của tin đại diện. NULL cả bốn nghĩa là chưa đo (ô ghi trước migration này hoặc bởi người ghi cũ: không biết,
khác với "không nêu" là `unstated_n`). CHECK `stat_cells_work_model_sum`: hoặc cả bốn NULL, hoặc cả bốn không NULL, không
âm và cộng bằng `n`. Hàng cũ giữ NULL sau khi nâng cấp; `aggregate` ghi đủ bốn số. Hạ cấp bỏ CHECK và các cột.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0011_haido_work_model"
down_revision: str | Sequence[str] | None = "0010_haido_snapshot_theta"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "haido"
COUNTS = ("remote_n", "hybrid_n", "onsite_n", "unstated_n")


def upgrade() -> None:
    op.add_column("job_posting_facts", sa.Column("work_model", sa.Text()), schema=SCHEMA)
    for name in COUNTS:
        op.add_column("stat_cells", sa.Column(name, sa.Integer()), schema=SCHEMA)
    op.create_check_constraint(
        "stat_cells_work_model_sum",
        "stat_cells",
        "(remote_n IS NULL AND hybrid_n IS NULL AND onsite_n IS NULL AND unstated_n IS NULL) OR "
        "(remote_n IS NOT NULL AND hybrid_n IS NOT NULL AND onsite_n IS NOT NULL AND unstated_n IS NOT NULL "
        "AND remote_n >= 0 AND hybrid_n >= 0 AND onsite_n >= 0 AND unstated_n >= 0 "
        "AND remote_n + hybrid_n + onsite_n + unstated_n = n)",
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_constraint("stat_cells_work_model_sum", "stat_cells", schema=SCHEMA, type_="check")
    for name in reversed(COUNTS):
        op.drop_column("stat_cells", name, schema=SCHEMA)
    op.drop_column("job_posting_facts", "work_model", schema=SCHEMA)
