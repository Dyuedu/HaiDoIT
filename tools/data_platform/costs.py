"""Cost pilot uses measured daily totals, not row-count-based price guesses."""

import math
from datetime import date


def cost_report(measurements):
    days = measurements["days"]
    if not days or len({row["date"] for row in days}) != len(days):
        raise ValueError("Pilot needs distinct measured days")
    values = [measurements["fixed_monthly_usd"]]
    daily = []
    for row in days:
        date.fromisoformat(row["date"])
        components = [
            row.get(key) for key in ("spark", "bigquery", "storage", "network")
        ]
        if any(value is None for value in components):
            raise ValueError("Missing measured cost component")
        daily.append(sum(components))
        values.extend(components)
    if any(
        not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in values
    ):
        raise ValueError("Costs must be finite and nonnegative")
    projected = sum(daily) / len(days) * 31 + measurements["fixed_monthly_usd"]
    return {
        "pilot_days": len(days),
        "projected_monthly_usd": projected,
        "within_target": projected <= 50,
    }


def admit_schedule(evidence):
    if evidence.get("pilot_days", 0) < 3:
        raise ValueError("Scheduled cloud runs need a measured three-day cost pilot")
    value = evidence.get("projected_monthly_usd", float("inf"))
    if not math.isfinite(value) or not 0 <= value <= 50:
        raise ValueError("Scheduled cloud runs exceed the USD 50 target")
