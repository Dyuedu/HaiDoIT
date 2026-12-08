"""Run with spark-submit locally or Managed Spark. Bronze validation precedes submission."""

import argparse


def split_invalid(events):
    """Keep malformed payloads as a separate artifact; the driver blocks publication."""
    from pyspark.sql import functions as f
    from pyspark.sql import types as t

    @f.udf(t.StringType())
    def reason(payload):
        import json

        try:
            value = json.loads(payload)
            for field in ("company", "title", "description"):
                if value.get(field) is not None and not isinstance(value[field], str):
                    return f"{field} must be text or null"
        except (ValueError, TypeError, AttributeError):
            return "Invalid JSON object"
        return None

    checked = events.withColumn("reason", reason("payload"))
    return checked.filter("reason is null").drop("reason"), checked.filter(
        "reason is not null"
    )


def transform(events):
    from pyspark.sql import Window
    from pyspark.sql import functions as f
    from pyspark.sql import types as t

    payload_schema = t.StructType(
        [
            t.StructField("job_url", t.StringType()),
            t.StructField("company", t.StringType()),
            t.StructField("title", t.StringType()),
            t.StructField("description", t.StringType()),
        ]
    )
    parsed = events.dropDuplicates(["event_id"]).withColumn(
        "_p", f.from_json("payload", payload_schema)
    )

    # Java regex uses Unicode character classes explicitly to match Python's \w.
    def norm(column):
        return f.trim(
            f.regexp_replace(
                f.regexp_replace(
                    f.lower(f.coalesce(column, f.lit(""))), r"[^\p{L}\p{N}_\s]", " "
                ),
                r"\s+",
                " ",
            )
        )

    good = (
        parsed.withColumn("company_norm", norm(f.col("_p.company")))
        .withColumn("title_norm", norm(f.col("_p.title")))
        .drop("_p")
    )
    by_url = Window.partitionBy(
        "source", f.get_json_object("payload", "$.job_url")
    ).orderBy("event_id")
    unique = (
        good.withColumn("_url_rank", f.row_number().over(by_url))
        .filter("_url_rank = 1")
        .drop("_url_rank")
    )

    # Match Python richer(): description presence, populated top-level fields, deterministic event_id.
    @f.udf(t.IntegerType())
    def filled(payload):
        import json

        return sum(v not in (None, "", []) for v in json.loads(payload).values())

    description = f.trim(
        f.coalesce(f.get_json_object("payload", "$.description"), f.lit(""))
    )
    ranked = unique.withColumn("_has_desc", f.length(description) > 0).withColumn(
        "_filled", filled("payload")
    )
    group = Window.partitionBy("source", "company_norm", "title_norm").orderBy(
        f.desc("_has_desc"), f.desc("_filled"), "event_id"
    )
    ranked = ranked.withColumn("_winner", f.first("event_id").over(group)).withColumn(
        "_rank", f.row_number().over(group)
    )
    winners = ranked.filter("_rank = 1").select(*good.columns)
    url_winners = unique.select(
        "source",
        f.get_json_object("payload", "$.job_url").alias("_url"),
        f.col("event_id").alias("_url_event"),
    )
    # Map all original events (including URL duplicates) to the extraction representative.
    mapping = ranked.select(
        f.col("event_id").alias("_url_event"),
        f.col("_winner").alias("representative_event_id"),
    )
    members = (
        good.withColumn("_url", f.get_json_object("payload", "$.job_url"))
        .join(url_winners, ["source", "_url"])
        .join(mapping, "_url_event")
        .select("event_id", "representative_event_id")
    )
    return good, winners, members


def main():
    from pyspark.sql import SparkSession

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, nargs="+")
    parser.add_argument("--output", required=True)
    parser.add_argument("--partitions", type=int, default=4)
    args = parser.parse_args()
    if args.partitions < 1:
        parser.error("partitions must be positive")
    spark = SparkSession.builder.appName("haido-silver").getOrCreate()
    try:
        events = spark.read.parquet(*args.input).repartition(args.partitions)
        valid, quarantine = split_invalid(events)
        good, winners, members = transform(valid)
        winners.explain(mode="formatted")
        for name, frame in [
            ("facts", good),
            ("extraction", winners),
            ("members", members),
            ("quarantine", quarantine),
        ]:
            frame.write.mode("errorifexists").parquet(f"{args.output}/{name}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
