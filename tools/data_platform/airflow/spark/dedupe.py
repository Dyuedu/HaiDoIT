"""Gộp tin trùng giữa các nguồn bằng PySpark (Dataproc Serverless).

Đọc toàn bộ bronze postings trên GCS, lấy bản mới nhất của mỗi tin (source, job_url),
gán cụm bằng đúng khóa của haido_core.domain.cluster (#100): công ty + chức danh đã chuẩn hóa.
Thiếu công ty hoặc chức danh thì tin đứng riêng. Ghi Parquet:
  posting_key, source, job_url, company, title, cluster_id, cluster_size, n_sources

    spark-submit dedupe.py --postings gs://haido-data-bronze/bronze/postings --output gs://.../run=X
"""
from __future__ import annotations

import argparse

try:  # trong repo
    from haido_core.domain.cluster import identity_key
except ImportError:  # trên Dataproc: cluster.py gửi kèm qua pythonFileUris
    from cluster import identity_key


def transform(bronze):
    from pyspark.sql import Window
    from pyspark.sql import functions as f
    from pyspark.sql import types as t

    key_udf = f.udf(identity_key, t.StringType())

    latest = Window.partitionBy("source", "job_url").orderBy(
        f.desc("snapshot_id"), f.desc("ingested_at"), f.desc("line_no")
    )
    postings = (
        bronze.filter(f.col("job_url").isNotNull())
        .withColumn("_rn", f.row_number().over(latest))
        .filter("_rn = 1")
        .select(
            f.concat_ws("|", "source", "job_url").alias("posting_key"),
            "source",
            "job_url",
            f.get_json_object("payload", "$.company").alias("company"),
            f.get_json_object("payload", "$.title").alias("title"),
        )
    )
    keyed = postings.withColumn("_key", key_udf("company", "title")).withColumn(
        "cluster_id",
        f.when(f.col("_key").isNull(), f.concat(f.lit("p:"), "posting_key")).otherwise(f.concat(f.lit("k:"), "_key")),
    )
    by_cluster = Window.partitionBy("cluster_id")
    return (
        keyed.withColumn("cluster_size", f.count("*").over(by_cluster))
        .withColumn("n_sources", f.size(f.collect_set("source").over(by_cluster)))
        .drop("_key")
    )


def main(argv=None):
    from pyspark.sql import SparkSession

    ap = argparse.ArgumentParser()
    ap.add_argument("--postings", required=True, help="gs://.../bronze/postings (hive: source=, snapshot_id=)")
    ap.add_argument("--output", required=True)
    args = ap.parse_args(argv)
    spark = SparkSession.builder.appName("haido-dedupe").getOrCreate()
    try:
        bronze = spark.read.option("basePath", args.postings).parquet(args.postings)
        out = transform(bronze).coalesce(1)
        out.write.mode("errorifexists").parquet(args.output)
        multi = out.filter("n_sources > 1").select("cluster_id").distinct().count()
        print(f"dedupe: {out.count()} postings, {out.select('cluster_id').distinct().count()} clusters, {multi} cross-source")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
