"""Python reference; deterministic winners, provenance and quarantine are explicit."""

import json
import re

from tools.data_platform.contracts import validate_event


def norm(value):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", (value or "").lower())).strip()


def normalize(events):
    good, quarantine = {}, {}
    for row in events:
        try:
            validate_event(row)
            payload = json.loads(row["payload"])
            for field in ("company", "title", "description"):
                if payload.get(field) is not None and not isinstance(
                    payload[field], str
                ):
                    raise ValueError(f"{field} must be text or null")
            good[row["event_id"]] = dict(
                row,
                company_norm=norm(payload.get("company")),
                title_norm=norm(payload.get("title")),
            )
        except (ValueError, TypeError, KeyError) as exc:
            quarantine[row.get("event_id", "")] = {
                "event_id": row.get("event_id"),
                "reason": str(exc),
            }
    return sorted(good.values(), key=lambda r: r["event_id"]), sorted(
        quarantine.values(), key=lambda r: r["event_id"]
    )


def dedupe(rows):
    """Extraction-only dedupe: intra-source company/title. Observations stay separate."""
    by_url = {}
    for row in sorted(rows, key=lambda r: r["event_id"]):
        payload = json.loads(row["payload"])
        by_url.setdefault((row["source"], payload["job_url"]), row)
    groups = {}
    for row in by_url.values():
        key = (row["source"], row["company_norm"], row["title_norm"])
        groups.setdefault(key, []).append(row)
    result, representatives = [], {}
    for rows_in_group in groups.values():

        def winner_key(row):
            payload = json.loads(row["payload"])
            return (
                not bool((payload.get("description") or "").strip()),
                -sum(v not in (None, "", []) for v in payload.values()),
                row["event_id"],
            )

        winner = min(rows_in_group, key=winner_key)
        result.append(winner)
        representatives.update(
            {row["event_id"]: winner["event_id"] for row in rows_in_group}
        )
    members = []
    for row in rows:
        url = json.loads(row["payload"])["job_url"]
        url_representative = by_url[(row["source"], url)]["event_id"]
        members.append(
            {
                "event_id": row["event_id"],
                "representative_event_id": representatives[url_representative],
            }
        )
    return sorted(result, key=lambda r: r["event_id"]), sorted(
        members, key=lambda r: r["event_id"]
    )


def skill_mart(rows, vocabulary):
    clusters = {}
    vocab = set(vocabulary)
    for row in rows:
        skills = row["skills"]
        if skills is not None and not set(skills) <= vocab:
            raise ValueError("Unknown vocab code")
        state = clusters.setdefault(
            row["cluster_id"], {"scanned": False, "skills": set()}
        )
        if skills is not None:
            state["scanned"] = True
            state["skills"].update(skills)
    scanned = sum(c["scanned"] for c in clusters.values())
    return [
        {
            "skill": skill,
            "n": len(clusters),
            "n_with": (count := sum(skill in c["skills"] for c in clusters.values())),
            "n_scanned": scanned,
            "rate": count / scanned if scanned else 0.0,
        }
        for skill in sorted(vocab)
    ]
