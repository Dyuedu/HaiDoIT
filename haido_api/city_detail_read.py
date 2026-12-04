"""Đọc số đếm của các ô thành phố cho `GET /api/v1/city-detail` (FR-34, #181).

Đây là nơi duy nhất của `haido_api` nhắc bốn cột kiểu làm việc của `stat_cells` (`remote_n`, `hybrid_n`, `onsite_n`,
`unstated_n`, #164): chỉ đọc số `aggregate` đã ghi theo khóa, không tính lại (AD-7). Test
`tests/tools/test_gh164_ad7_work_model.py` chỉ cho phép module này.
"""

from datetime import date

import sqlalchemy as sa
from sqlalchemy import Connection

from haido_api.city_detail import ENTRY_GROUP, CityCell
from haido_core.db.tables import stat_cells

ALL = "all"


def read_city_cells(conn: Connection, day: date, city: str, level: str, years: str) -> dict[tuple[str, str], CityCell]:
    """Ô của một thành phố ở mốc số năm `years`, khóa `(cấp, vai trò)`: cấp `level`, mọi cấp và `entry` cho tỷ lệ entry-level.

    Bốn cột kiểu làm việc đều NULL là chưa đo (`work = None`). NULL một phần giữ nguyên trong `work`: ô nào được đọc làm
    `work_model` thì `build_city_detail` ném `RuntimeError`, ô vai trò khác không bị kiểm.
    """
    t = stat_cells
    stmt = sa.select(
        t.c.role, t.c.seniority, t.c.n, t.c.seniority_mix, t.c.remote_n, t.c.hybrid_n, t.c.onsite_n, t.c.unstated_n
    ).where(
        t.c.snapshot_id == day,
        t.c.scope == city,
        t.c.branch == ALL,
        t.c.years == years,
        t.c.seniority.in_({level, ALL, ENTRY_GROUP}),
    )
    out: dict[tuple[str, str], CityCell] = {}
    for r in conn.execute(stmt):
        counts = (r.remote_n, r.hybrid_n, r.onsite_n, r.unstated_n)
        work = None if all(c is None for c in counts) else counts
        out[(r.seniority, r.role)] = CityCell(r.n, dict(r.seniority_mix), work)
    return out
