"""Typed warehouse inputs shared by DuckDB labs and GCP loads."""

import pyarrow as pa

from tools.data_platform.contracts import canonical

KEY = [
    (key, pa.string())
    for key in ("snapshot_id", "role", "branch", "seniority", "years", "scope")
]
INPUT_SCHEMAS = {
    "cells": pa.schema(
        KEY
        + [
            (k, pa.int64())
            for k in (
                "n",
                "years_unstated",
                "remote_n",
                "hybrid_n",
                "onsite_n",
                "unstated_n",
            )
        ]
        + [("seniority_mix", pa.string()), ("config_version", pa.string())]
    ),
    "cell_members": pa.schema(
        KEY + [("cluster_id", pa.string()), ("scanned", pa.bool_())]
    ),
    "cluster_skills": pa.schema(
        KEY + [("cluster_id", pa.string()), ("skill", pa.string())]
    ),
    "vocabulary": pa.schema([("skill", pa.string()), ("vocab_version", pa.string())]),
    "expected_skill_rates": pa.schema(
        KEY
        + [
            ("skill", pa.string()),
            ("n_with", pa.int64()),
            ("n_scanned", pa.int64()),
            ("rate", pa.float64()),
            ("vocab_version", pa.string()),
        ]
    ),
    "city_shares": pa.schema(
        [
            (k, pa.string())
            for k in ("snapshot_id", "role", "seniority", "years", "city")
        ]
        + [("share", pa.float64())]
    ),
    "sources": pa.schema([("snapshot_id", pa.string()), ("source", pa.string())]),
    "lifecycle": pa.schema(
        [
            (k, pa.string())
            for k in (
                "snapshot_id",
                "posting_id",
                "first_seen",
                "last_seen",
                "config_version",
            )
        ]
        + [(k, pa.int64()) for k in ("times_seen", "repost_count")]
        + [("absent", pa.bool_()), ("in_window", pa.bool_())]
    ),
}


def input_rows(bundle):
    return dict(
        bundle["inputs"],
        cells=[
            dict(r, seniority_mix=canonical(r["seniority_mix"]))
            for r in bundle["tables"]["stat_cells"]
        ],
        expected_skill_rates=bundle["tables"]["stat_skill_rates"],
        city_shares=bundle["tables"]["stat_city_shares"],
        sources=bundle["tables"]["stat_sources"],
        lifecycle=bundle["tables"]["stat_job_lifecycle"],
    )
