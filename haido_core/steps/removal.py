"""Ghi yêu cầu gỡ từ email và áp dụng vào kỳ tổng hợp kế tiếp (#128)."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from urllib.parse import urlsplit

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert

from haido_core.db.tables import removal_requests, snapshots
from haido_core.domain.lifecycle import snapshot_id_at

_REMOVAL_LOCK = 12_260_128
_RESPONSE_WINDOW = timedelta(hours=48)


@dataclass(frozen=True, slots=True)
class RemovalResponse:
    responded_at: datetime
    on_time: bool


def lock_removals(conn: sa.Connection) -> None:
    conn.execute(sa.select(sa.func.pg_advisory_xact_lock(_REMOVAL_LOCK)))


def record_removal(conn: sa.Connection, source: str, source_url: str, received_at: datetime) -> int:
    """Ghi URL đúng như nguồn nhận diện, không ghi người gửi hay thân thư."""
    source, source_url = source.strip().lower(), source_url.strip()
    url = urlsplit(source_url)
    if received_at.utcoffset() is None:
        raise ValueError("received_at cần múi giờ.")
    if not source or url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password:
        raise ValueError("Cần mã nguồn và URL tin hợp lệ.")
    lock_removals(conn)
    request = insert(removal_requests).values(
        source=source, source_url=source_url, received_at=received_at,
        effective_snapshot=date.fromisoformat(snapshot_id_at(received_at)),
    )
    inserted = conn.scalar(request.on_conflict_do_nothing().returning(removal_requests.c.id))
    if inserted is not None:
        return inserted
    return conn.execute(
        sa.select(removal_requests.c.id).where(
            removal_requests.c.source == source, removal_requests.c.source_url == source_url,
        )
    ).scalar_one()


def mark_responded(conn: sa.Connection, request_id: int, responded_at: datetime) -> RemovalResponse:
    if responded_at.utcoffset() is None:
        raise ValueError("responded_at cần múi giờ.")
    row = conn.execute(
        sa.select(removal_requests).where(removal_requests.c.id == request_id).with_for_update()
    ).one_or_none()
    if row is None:
        raise ValueError("Không tìm thấy yêu cầu gỡ tin.")
    if responded_at < row.received_at:
        raise ValueError("Thời điểm phản hồi đứng trước lúc nhận yêu cầu.")
    if row.responded_at is None:
        conn.execute(removal_requests.update().where(removal_requests.c.id == request_id).values(responded_at=responded_at))
    else:
        responded_at = row.responded_at
    return RemovalResponse(responded_at, responded_at - row.received_at <= _RESPONSE_WINDOW)


def applicable_removals(conn: sa.Connection, day: date) -> tuple[int, set[tuple[str, str]]]:
    rows = conn.execute(
        sa.select(removal_requests.c.id, removal_requests.c.source, removal_requests.c.source_url)
        .where(removal_requests.c.effective_snapshot <= day)
        .order_by(removal_requests.c.id)
    ).all()
    return (rows[-1].id if rows else 0), {(row.source, row.source_url) for row in rows}


def note_applied(conn: sa.Connection, day: date, through: int) -> None:
    conn.execute(snapshots.update().where(snapshots.c.snapshot_id == day).values(removals_through=through))


def removals_changed(conn: sa.Connection, day: date) -> bool:
    applied = conn.scalar(sa.select(snapshots.c.removals_through).where(snapshots.c.snapshot_id == day)) or 0
    return conn.scalar(sa.select(sa.exists().where(
        removal_requests.c.effective_snapshot <= day, removal_requests.c.id > applied,
    ))) is True
