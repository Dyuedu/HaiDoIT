"""Frozen-input domain bridge: preserve tested semantics while moving storage/SQL.

No database reads, no wall clock, no LLM calls. The SQL skill mart is independently
checked against the existing domain. Other aggregates deliberately reuse that domain.
"""

import json
from dataclasses import asdict
from datetime import date

from tools.data_platform.contracts import posting_id
from tools.data_platform.provenance import configuration


def build_snapshot(history, snapshot, *, rules=None, classify=None, baseline=None):
    from haido_core.config import load_classify_config, load_rules
    from haido_core.db.scraper_source import SourceFactsRow
    from haido_core.domain.aggregate import aggregate_city_shares, sources_in_window
    from haido_core.domain.classify import Classification, counts_in_aggregate
    from haido_core.domain.cluster import ClusterMember, collapse_clusters
    from haido_core.domain.lifecycle import Observation, SourceRun, job_lifecycle
    from haido_core.domain.population import (
        CountedPosting,
        matches_cell,
        postings_in_window,
        window_start,
    )
    from haido_core.domain.registry import CellKey, PostingFacts
    from haido_core.domain.skill_rates import aggregate_skill_rates
    from haido_core.steps.aggregate import _stored_or_fresh
    from haido_core.steps.ingest import FactLabeler, PlannedFact
    from haido_core.vocab.skills import load_seed_skills, seed_version

    rules, cfg = rules or load_rules(), classify or load_classify_config()
    labeler = FactLabeler(cfg)
    day = date.fromisoformat(snapshot)
    selected = {}
    for rows, listing, manifest in history:
        if baseline and manifest["snapshot_id"] <= baseline["cutoff"]:
            continue
        if manifest["snapshot_id"] > snapshot:
            continue
        key = (manifest["source"], manifest["snapshot_id"])
        rank = (manifest.get("captured_at", ""), manifest["batch_id"])
        if key not in selected or rank > selected[key][0]:
            selected[key] = (rank, rows, listing, manifest)
    facts, origins, runs, observations, postings = {}, {}, [], [], {}
    if baseline:
        if baseline.get("schema_version") != 1 or baseline["cutoff"] > snapshot:
            raise ValueError("Unsupported baseline or future cutoff")
        legacy = baseline["tables"]
        postings.update({r["id"]: dict(r) for r in legacy["job_postings"]})
        runs.extend(
            SourceRun(r["source"], r["snapshot_id"], r["success"])
            for r in legacy["pipeline_runs"]
        )
        observations.extend(
            Observation(r["posting_id"], r["source"], r["snapshot_id"])
            for r in legacy["job_observations"]
        )
        for row in sorted(
            legacy["job_posting_facts"],
            key=lambda r: (r["snapshot_id"], r["posting_id"]),
        ):
            pid = row["posting_id"]
            values = {
                k: v
                for k, v in row.items()
                if k not in ("posting_id", "snapshot_id", "source")
            }
            values["skills"] = (
                tuple(sorted(values["skills"].items()))
                if values.get("skills") is not None
                else None
            )
            facts[pid] = PlannedFact(
                source=postings[pid]["source"],
                source_url=postings[pid]["source_url"],
                **values,
            )
            origins[pid] = f"legacy:{pid}:{row['snapshot_id']}"
    for _, rows, listing, manifest in sorted(
        selected.values(), key=lambda x: (x[3]["snapshot_id"], x[3]["source"])
    ):
        source, observed_day = manifest["source"], manifest["snapshot_id"]
        runs.append(SourceRun(source, observed_day, listing["listing_complete"]))
        for url in listing["job_urls"]:
            pid = posting_id(source, url)
            postings[pid] = {"id": pid, "source": source, "source_url": url}
            observations.append(Observation(pid, source, observed_day))
        for row in sorted(rows, key=lambda r: (r["observed_at"], r["event_id"])):
            payload = json.loads(row["payload"])
            pid = row["posting_id"]
            postings[pid] = {
                "id": pid,
                "source": source,
                "source_url": payload["job_url"],
            }
            facts[pid] = labeler.label(
                source,
                SourceFactsRow(
                    job_url=payload["job_url"],
                    title=payload.get("title"),
                    company=payload.get("company"),
                    location=payload.get("location"),
                    experience_level=payload.get("experience_level"),
                    job_level=payload.get("job_level"),
                    years_min=payload.get("years_experience_min"),
                    text=payload.get("description_consolidated")
                    or payload.get("description"),
                    work_model=payload.get("work_model"),
                ),
            )
            origins[pid] = row["event_id"]
    runs = list({(r.source, r.snapshot_id): r for r in runs}.values())
    observations = list(
        {(o.source, o.snapshot_id, o.job_id): o for o in observations}.values()
    )
    lives = job_lifecycle(runs, observations, snapshot, window_days=rules.window_days)
    by_life = {life.job_id: life for life in lives}
    current_vocab = seed_version()
    for life in lives:
        fact = facts.get(life.job_id)
        if (
            fact
            and date.fromisoformat(life.last_seen)
            >= window_start(day, rules.window_days)
            and (
                fact.classify_version != cfg.version
                or (fact.skills is not None and fact.vocab_version != current_vocab)
            )
        ):
            raise ValueError(
                "Baseline classification/vocabulary is stale; require redacted source evidence before refreshing"
            )
    members = []
    for life in lives:
        if life.source in rules.excluded_sources:
            continue
        fact = facts.get(life.job_id)
        members.append(
            ClusterMember(
                life.job_id,
                life.source,
                postings[life.job_id]["source_url"],
                fact.company if fact else None,
                fact.title if fact else None,
                fact.location_text if fact else None,
                fact.experience_level if fact else None,
                fact.job_level if fact else None,
            )
        )
    counted, source_rows, membership = [], [], []
    for cluster in collapse_clusters(members, source_rank=rules.source_priority):
        fact = facts.get(cluster.representative_id)
        if fact is None:
            continue
        level_text = " ".join(
            part for part in (fact.job_level, fact.experience_level) if part
        )
        fresh = labeler.classifier.classify(
            PostingFacts(
                fact.title or "",
                postings[cluster.representative_id]["source"],
                None,
                level_text or None,
                fact.location_text,
                years_min=fact.years_min,
            )
        )
        assert isinstance(fresh, Classification)
        classification = _stored_or_fresh(fact.version(), fresh, cfg)
        if not counts_in_aggregate(classification):
            continue
        skill_sets = [
            frozenset(code for code, mentions in facts[m].skills if mentions > 0)
            for m in cluster.member_ids
            if m in facts
            and facts[m].skills is not None
            and date.fromisoformat(by_life[m].last_seen)
            >= window_start(day, rules.window_days)
        ]
        counted.append(
            CountedPosting(
                cluster.cluster_id,
                max(
                    date.fromisoformat(by_life[m].last_seen) for m in cluster.member_ids
                ),
                rules.role_codes[
                    cfg.report_as.get(classification.role, classification.role)
                ],
                rules.city_codes[classification.city],
                rules.level_codes[classification.seniority],
                fact.years_min,
                frozenset().union(*skill_sets) if skill_sets else None,
                classification.work_model,
            )
        )
        for member in cluster.member_ids:
            source_rows.append(
                (
                    postings[member]["source"],
                    date.fromisoformat(by_life[member].last_seen),
                )
            )
            membership.append(
                {
                    "posting_id": member,
                    "cluster_id": cluster.cluster_id,
                    "representative_id": cluster.representative_id,
                }
            )
    aggregate = aggregate_city_shares(
        day,
        counted,
        roles=rules.roles,
        cities=tuple(rules.city_codes.values()),
        levels=tuple(rules.level_codes.values()),
        window_days=rules.window_days,
        level_options=rules.level_options,
        level_groups=rules.level_groups,
        years_options=rules.years_options,
        always_cities=rules.always_cities,
    )
    vocab_version = seed_version()
    vocabulary = [s.code for s in load_seed_skills()]
    rates = aggregate_skill_rates(
        day,
        counted,
        aggregate.cells,
        skills=vocabulary,
        window_days=rules.window_days,
        level_groups=rules.level_groups,
        vocab_version=vocab_version,
    )
    cells = [
        dict(
            asdict(c),
            snapshot_id=snapshot,
            branch="all",
            config_version=rules.config_version,
        )
        for c in aggregate.cells
    ]
    shares = [dict(asdict(c), snapshot_id=snapshot) for c in aggregate.shares]
    skill_rows = [dict(asdict(r), snapshot_id=snapshot, branch="all") for r in rates]
    cell_members, cluster_skills = [], []
    for cell in cells:
        if cell["scope"] != "vn" or cell["years"] != "any":
            continue
        levels = (
            (None,)
            if cell["seniority"] == "all"
            else rules.level_groups.get(cell["seniority"], (cell["seniority"],))
        )
        for posting in postings_in_window(counted, day, rules.window_days):
            if not any(
                matches_cell(
                    posting, CellKey(snapshot, cell["role"], None, level, "vn")
                )
                for level in levels
            ):
                continue
            key = {
                k: cell[k]
                for k in (
                    "snapshot_id",
                    "role",
                    "branch",
                    "seniority",
                    "years",
                    "scope",
                )
            }
            cell_members.append(
                dict(
                    key,
                    cluster_id=posting.cluster_id,
                    scanned=posting.skills is not None,
                )
            )
            cluster_skills.extend(
                dict(key, cluster_id=posting.cluster_id, skill=skill)
                for skill in (posting.skills or ())
            )
    today_runs = []
    for _, _, listing, manifest in selected.values():
        if manifest["snapshot_id"] == snapshot:
            today_runs.append(
                {
                    "source": manifest["source"],
                    "success": listing["listing_complete"],
                    "mode": "auto",
                    "seen_count": len(set(listing["job_urls"])),
                    "error": listing.get("error"),
                    "snapshot_id": snapshot,
                }
            )
    success = {run["source"] for run in today_runs if run["success"]}
    failed = sorted(set(rules.auto_sources) - success)
    current_facts = []
    for pid, fact in facts.items():
        value = asdict(fact)
        value.pop("source")
        value.pop("source_url")
        value["skills"] = dict(value["skills"]) if value["skills"] is not None else None
        current_facts.append(dict(value, posting_id=pid, snapshot_id=snapshot))
    tables = {
        "job_postings": sorted(postings.values(), key=lambda r: r["id"]),
        "pipeline_runs": today_runs,
        "job_observations": [
            {"posting_id": o.job_id, "source": o.source, "snapshot_id": snapshot}
            for o in observations
            if o.snapshot_id == snapshot
        ],
        "job_posting_facts": current_facts,
        "stat_job_lifecycle": [
            {
                "posting_id": l.job_id,
                "snapshot_id": snapshot,
                "times_seen": l.times_seen,
                "first_seen": l.first_seen,
                "last_seen": l.last_seen,
                "repost_count": l.repost_count,
                "absent": l.absent,
                "in_window": l.in_window,
                "config_version": rules.config_version,
            }
            for l in lives
        ],
        "stat_cells": cells,
        "stat_city_shares": shares,
        "stat_skill_rates": skill_rows,
        "stat_sources": [
            {"snapshot_id": snapshot, "source": source}
            for source in sources_in_window(
                day, source_rows, window_days=rules.window_days
            )
        ],
    }
    return {
        "schema_version": 1,
        "configuration": configuration(rules, cfg.version, vocab_version),
        "snapshot_id": snapshot,
        "status": "partial" if failed else "published",
        "sources_failed": failed,
        "theta_version": rules.theta_version,
        "vocab_version": vocab_version,
        "tables": tables,
        "inputs": {
            "cell_members": cell_members,
            "cluster_skills": cluster_skills,
            "vocabulary": [
                {"skill": s, "vocab_version": vocab_version} for s in vocabulary
            ],
        },
        "lineage": [
            {"posting_id": p, "event_id": e} for p, e in sorted(origins.items())
        ],
        "cluster_members": membership,
    }
