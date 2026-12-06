"""Xuất một hàng cho mỗi phiên hoàn tất, giữ quyết định sau cùng theo kỹ năng."""

import csv
import json
import sys
from typing import Any

import sqlalchemy as sa

from haido_core.db.engine import make_read_engine

_EXPORT = sa.text("""
    SELECT id AS session_id, group_code, role, guessed_skills, device, clarity_before, clarity_after,
           will_act, fixture, flipped, rating_haido, rating_baseline, preferred,
           COALESCE((
               SELECT jsonb_object_agg(latest.skill, latest.decision)
               FROM (
                   SELECT DISTINCT ON (skill) skill, decision
                   FROM haido.eval_events WHERE session_id = s.id ORDER BY skill, id DESC
               ) AS latest
           ), '{}'::jsonb) AS decisions
    FROM haido.eval_sessions AS s
    WHERE completed_at IS NOT NULL
    ORDER BY completed_at, id
""")


def export_completed(conn: sa.Connection) -> list[dict[str, Any]]:
    return [dict(row) for row in conn.execute(_EXPORT).mappings()]


def main() -> None:
    """Xuất CSV ra stdout từ môi trường vận hành có quyền đọc đã cấp."""
    engine = make_read_engine()
    try:
        with engine.connect() as conn:
            rows = export_completed(conn)
        if not rows:
            return
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value
                for key, value in row.items()
            })
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
