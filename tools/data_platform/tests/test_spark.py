import json

import pytest

from tools.data_platform.contracts import UTC
from tools.data_platform.tests.test_batches import batch
from tools.data_platform.transform import dedupe, normalize


@pytest.mark.spark
def test_spark_winners_and_membership_match_python_across_partitions():
    from pyspark.sql import SparkSession

    from tools.data_platform.spark_job import split_invalid, transform

    spark = (
        SparkSession.builder.master("local[2]").appName("haido-parity").getOrCreate()
    )
    try:
        events = batch()
        other = dict(events[0], event_id="b", posting_id="b")
        # Silver input is validated by the bronze reader before Spark starts.
        payload = json.loads(other["payload"])
        payload["job_url"] = "https://zalo.example/b"
        payload["description"] = ""
        other["payload"] = json.dumps(payload)
        rows, _ = normalize(events)
        # Use valid second event, preserving stable identity.
        from datetime import datetime

        from tools.data_platform.contracts import event

        events += [
            event(
                "zalo",
                "2026-12-08",
                "run-1",
                payload,
                datetime(2026, 12, 8, tzinfo=UTC),
            )
        ]
        version = json.loads(events[0]["payload"])
        version["description"] += " Java"
        events.append(
            event(
                "zalo",
                "2026-12-08",
                "run-1",
                version,
                datetime(2026, 12, 8, tzinfo=UTC),
            )
        )
        events.append(events[-1])
        bad_payload = dict(version, company=42)
        bad = event(
            "zalo",
            "2026-12-08",
            "run-1",
            bad_payload,
            datetime(2026, 12, 8, tzinfo=UTC),
        )
        valid, quarantine = split_invalid(spark.createDataFrame([*events, bad]))
        assert valid.count() == len(events)
        assert quarantine.select("event_id").first()[0] == bad["event_id"]
        rows, _ = normalize(events)
        expected, expected_members = dedupe(rows)
        for partitions in [1, 3]:
            good, winners, members = transform(
                spark.createDataFrame(events).repartition(partitions)
            )
            assert (
                sorted(
                    (r.asDict() for r in winners.collect()), key=lambda x: x["event_id"]
                )
                == expected
            )
            assert (
                sorted(
                    (r.asDict() for r in members.collect()), key=lambda x: x["event_id"]
                )
                == expected_members
            )
            assert good.count() == len({row["event_id"] for row in events})
    finally:
        spark.stop()
