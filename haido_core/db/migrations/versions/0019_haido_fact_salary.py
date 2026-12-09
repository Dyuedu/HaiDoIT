"""Lương đăng tuyển đã giải của tin (#191, DEC-10 #136, US-A9 #118).

Revision ID: 0019_haido_fact_salary
Revises: 0018_haido_posting_distributions
Create Date: 2026-12-09 09:00:00

`job_posting_facts.salary_vnd_month` (integer, nullable): lương đăng tuyển đã giải của tin, VND một tháng gross (khoảng lấy trung điểm,
"Từ A" lấy A, "Tới B" lấy B nhân 0,9, theo năm chia 12; xem `haido_core/domain/salary.py`). NULL là tin không ghi lương dạng số dùng
được, hoặc hàng cũ chưa được giải. `job_posting_facts.salary_version` (text, nullable): phiên bản bộ giải (`[salary].parser_version`
của `config/rules.toml`) đã giải số đó; NULL ở hàng cũ. Cột thứ hai làm `ingest` giải lại các tin còn trong cửa sổ sau một lượt (như
`vocab_version`, 0009). Không có cột nào chứa chữ lương (AD-11). Không đổi bảng khác: `stat_posting_distributions.measure = 'salary'`
đã có trong CHECK của 0018. Hạ cấp bỏ hai cột.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0019_haido_fact_salary"
down_revision: str | Sequence[str] | None = "0018_haido_posting_distributions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "haido"


def upgrade() -> None:
    op.add_column("job_posting_facts", sa.Column("salary_vnd_month", sa.Integer()), schema=SCHEMA)
    op.add_column("job_posting_facts", sa.Column("salary_version", sa.Text()), schema=SCHEMA)


def downgrade() -> None:
    op.drop_column("job_posting_facts", "salary_version", schema=SCHEMA)
    op.drop_column("job_posting_facts", "salary_vnd_month", schema=SCHEMA)
