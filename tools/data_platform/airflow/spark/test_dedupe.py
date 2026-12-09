"""Job Spark gộp tin chéo nguồn: cùng cụm như haido_core.domain.cluster (#100) trên cùng đầu vào."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from haido_core.domain.cluster import ClusterMember, collapse_clusters  # noqa: E402

import dedupe  # noqa: E402

T0 = datetime(2026, 12, 9, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def spark():
    import os

    from pyspark.sql import SparkSession

    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYTHONPATH"] = os.pathsep.join([str(ROOT), str(Path(__file__).resolve().parent)])
    s = SparkSession.builder.master("local[1]").appName("test").config("spark.ui.enabled", "false").getOrCreate()
    yield s
    s.stop()


def row(source, url, company, title, snapshot="2026-12-09", line_no=0, **extra):
    payload = {"site": source, "job_url": url, "company": company, "title": title, **extra}
    return (line_no, url, T0, json.dumps(payload, ensure_ascii=False), source, snapshot)


def bronze(spark, rows):
    return spark.createDataFrame(rows, "line_no long, job_url string, ingested_at timestamp, payload string, source string, snapshot_id string")


def test_cung_tin_tren_hai_nguon_vao_mot_cum(spark):
    df = bronze(spark, [
        row("topcv", "https://topcv/1", "CÔNG TY TNHH FPT Software", "Java Developer"),
        row("itviec", "https://itviec/9", "FPT Software", "Java  Developer!"),
        row("itviec", "https://itviec/10", "FPT Software", "Python Developer"),
    ])
    out = {r.posting_key: r for r in dedupe.transform(df).collect()}
    a, b, c = out["topcv|https://topcv/1"], out["itviec|https://itviec/9"], out["itviec|https://itviec/10"]
    assert a.cluster_id == b.cluster_id != c.cluster_id
    assert (a.cluster_size, a.n_sources) == (2, 2)
    assert (c.cluster_size, c.n_sources) == (1, 1)


def test_thieu_cong_ty_thi_dung_rieng(spark):
    df = bronze(spark, [
        row("zalo", "https://zalo/1", None, "QC Engineer"),
        row("topdev", "https://topdev/1", None, "QC Engineer"),
    ])
    out = dedupe.transform(df).collect()
    assert len({r.cluster_id for r in out}) == 2
    assert all(r.cluster_id.startswith("p:") for r in out)


def test_ban_moi_nhat_cua_mot_tin_duoc_dung(spark):
    df = bronze(spark, [
        row("topcv", "https://topcv/1", "A Corp", "Old Title", snapshot="2026-12-08"),
        row("topcv", "https://topcv/1", "A Corp", "New Title", snapshot="2026-12-09"),
    ])
    out = dedupe.transform(df).collect()
    assert len(out) == 1
    assert out[0].cluster_id.endswith("new title")


def test_khop_domain_collapse_clusters(spark):
    rows = [
        row("topcv", "https://topcv/1", "Công ty Cổ phần VNG", "Backend Engineer (Golang)"),
        row("itviec", "https://itviec/1", "VNG Corporation", "Backend Engineer Golang"),
        row("topdev", "https://topdev/1", "VNG", "backend engineer - golang"),
        row("careerlink", "https://cl/1", "Tiki", "Data Engineer"),
        row("zalo", "https://zalo/1", "", "Data Engineer"),
    ]
    spark_out = {r.posting_key: r.cluster_id for r in dedupe.transform(bronze(spark, rows)).collect()}
    members = [
        ClusterMember(f"{json.loads(p)['site']}|{u}", s, u, json.loads(p)["company"], json.loads(p)["title"], None, None, None)
        for (_, u, _, p, s, _) in rows
    ]
    domain_groups = {frozenset(c.member_ids) for c in collapse_clusters(members, source_rank=[])}
    spark_groups = {}
    for key, cid in spark_out.items():
        spark_groups.setdefault(cid, set()).add(key)
    assert {frozenset(g) for g in spark_groups.values()} == domain_groups
