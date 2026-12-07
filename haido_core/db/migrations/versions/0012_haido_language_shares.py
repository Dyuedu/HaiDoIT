"""Ngoại ngữ của tin và tỷ trọng ngoại ngữ theo vai trò (#176, #177, US-A6 #115).

Revision ID: 0012_haido_language_shares
Revises: 0011_haido_work_model
Create Date: 2026-12-07 09:00:00

`job_posting_facts.languages` (jsonb, nullable): `{"english": "plus", "japanese": "required"}`, mỗi giá trị là `required`, `plus` hoặc
`absent`; gán ở bước `ingest` cùng `classify_version`. NULL ở hàng cũ và ở tin không có văn bản JD (chưa quét). Cột không chứa chữ
nào của JD (AD-11).

`stat_language_shares`: mỗi (snapshot, vai trò, ngôn ngữ) một hàng cho ô entry toàn quốc, số năm `any`. `n_required`, `n_plus`:
số cụm có ngôn ngữ đó bắt buộc, điểm cộng; `n_scanned`: số cụm có JD và `languages` không NULL (mẫu số); "không nhắc" là
`n_scanned - n_required - n_plus`, không lưu. CHECK giữ số đếm không âm và `n_required + n_plus <= n_scanned`; ngôn ngữ thuộc danh sách
đóng. Không có khóa ngoại tới `stat_cells` (bảng này không lưu cấp/năm/phạm vi); `aggregate` kiểm `n_scanned <= n` của ô entry. Hạ cấp bỏ
bảng rồi bỏ cột.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = "0012_haido_language_shares"
down_revision: str | Sequence[str] | None = "0011_haido_work_model"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "haido"


def upgrade() -> None:
    op.add_column("job_posting_facts", sa.Column("languages", JSONB()), schema=SCHEMA)
    op.create_table(
        "stat_language_shares",
        sa.Column("snapshot_id", sa.Date(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("n_required", sa.Integer(), nullable=False),
        sa.Column("n_plus", sa.Integer(), nullable=False),
        sa.Column("n_scanned", sa.Integer(), nullable=False),
        sa.Column("config_version", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("snapshot_id", "role", "language"),
        sa.ForeignKeyConstraint(["snapshot_id"], [f"{SCHEMA}.snapshots.snapshot_id"], name="fk_stat_language_shares_snapshot"),
        sa.CheckConstraint("language IN ('english', 'japanese')", name="ck_stat_language_shares_language"),
        sa.CheckConstraint("n_required >= 0 AND n_plus >= 0", name="ck_stat_language_shares_counts"),
        sa.CheckConstraint("n_required + n_plus <= n_scanned", name="ck_stat_language_shares_scanned"),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("stat_language_shares", schema=SCHEMA)
    op.drop_column("job_posting_facts", "languages", schema=SCHEMA)
