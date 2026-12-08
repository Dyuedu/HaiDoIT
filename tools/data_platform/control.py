"""Fail-closed migration evidence. Historical replay never invokes a crawler."""

import math
from datetime import date, timedelta


def replay_dates(start, end):
    start, end = date.fromisoformat(start), date.fromisoformat(end)
    if end < start or (end - start).days > 365:
        raise ValueError("Replay range must be ordered and <= 366 days")
    return [
        (start + timedelta(days=i)).isoformat() for i in range((end - start).days + 1)
    ]


def admit_cutover(evidence, *, warehouse=False):
    required = 7 if warehouse else 3
    snapshots = evidence.get("snapshots", [])
    if len(snapshots) < required:
        raise ValueError("Insufficient parity snapshots")
    days = [s["snapshot_id"] for s in snapshots]
    if days != replay_dates(days[0], days[-1]):
        raise ValueError("Parity snapshots must be consecutive and unique")
    if not all(
        s.get("matched") is True and s.get("rollback_tested") is True for s in snapshots
    ):
        raise ValueError("Parity/rollback evidence missing")
    cost = evidence.get("projected_monthly_usd", float("inf"))
    if (
        not math.isfinite(cost)
        or cost < 0
        or cost > 50
        or evidence.get("pilot_days", 0) < 3
    ):
        raise ValueError("Cost pilot missing or exceeds $50/month")
    if warehouse and evidence.get("api_contract_passed") is not True:
        raise ValueError("API contract evidence missing")
