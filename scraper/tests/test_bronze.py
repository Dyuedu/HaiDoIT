"""#363 — bronze Parquet: raw đã redact của từng ngày lên lake, ghi một lần, không trùng.

Dùng LocalFileSystem của pyarrow trên thư mục tạm thay cho MinIO: cùng một hàm ghi,
chỉ khác filesystem truyền vào.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pyarrow.fs as pafs
import pyarrow.parquet as pq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bronze  # noqa: E402

NOW = datetime(2026, 12, 4, 19, 30, tzinfo=timezone.utc)
S1, S2 = "2026-12-04", "2026-12-05"


@pytest.fixture
def lake(tmp_path):
    root = tmp_path / "lake"
    root.mkdir()
    return pafs.LocalFileSystem(), root.as_posix()


def write_redacted(path: Path, rows: list[dict]) -> list[str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=False) for r in rows]
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    return lines


def job(i: int, site: str = "zalo") -> dict:
    return {"site": site, "job_url": f"https://{site}.example/job/{i}", "title": f"Job {i}", "description": "[đã xóa]"}


def parts(root: str, dataset: str, source: str, snapshot: str) -> list[Path]:
    d = Path(root) / "bronze" / dataset / f"source={source}" / f"snapshot_id={snapshot}"
    return sorted(d.glob("part-*.parquet"))


def test_luot_dau_ghi_moi_dong_vao_part_0(lake, tmp_path):
    fs, root = lake
    lines = write_redacted(tmp_path / "redacted" / "zalo.jsonl", [job(i) for i in range(5)])

    res = bronze.export_postings(fs, root, "zalo", tmp_path / "redacted" / "zalo.jsonl", S1, NOW)

    assert (res.status, res.rows) == ("written", 5)
    [part] = parts(root, "postings", "zalo", S1)
    assert part.name == "part-0.parquet"
    table = pq.read_table(part)
    assert table.column_names == ["line_no", "job_url", "ingested_at", "payload"]
    assert table.column("line_no").to_pylist() == [0, 1, 2, 3, 4]
    assert table.column("payload").to_pylist() == lines
    assert table.column("job_url").to_pylist()[2] == "https://zalo.example/job/2"
    assert table.column("ingested_at").to_pylist()[0] == NOW


def test_watermark_luot_sau_chi_ghi_dong_moi(lake, tmp_path):
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(5)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    write_redacted(f, [job(i) for i in range(7)])

    res = bronze.export_postings(fs, root, "zalo", f, S2, NOW)

    assert (res.status, res.rows) == ("written", 2)
    [part] = parts(root, "postings", "zalo", S2)
    assert pq.read_table(part).column("line_no").to_pylist() == [5, 6]
    assert len(parts(root, "postings", "zalo", S1)) == 1


def test_chay_lai_khong_dong_moi_thi_khong_ghi(lake, tmp_path):
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(3)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    before = parts(root, "postings", "zalo", S1)[0].read_bytes()

    res = bronze.export_postings(fs, root, "zalo", f, S1, NOW)

    assert (res.status, res.rows) == ("up_to_date", 0)
    assert len(parts(root, "postings", "zalo", S1)) == 1
    assert parts(root, "postings", "zalo", S1)[0].read_bytes() == before


def test_dong_moi_cung_ngay_thanh_part_1_khong_ghi_de(lake, tmp_path):
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(3)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    first = parts(root, "postings", "zalo", S1)[0].read_bytes()
    write_redacted(f, [job(i) for i in range(4)])

    res = bronze.export_postings(fs, root, "zalo", f, S1, NOW)

    assert (res.status, res.rows) == ("written", 1)
    p0, p1 = parts(root, "postings", "zalo", S1)
    assert (p0.name, p1.name) == ("part-0.parquet", "part-1.parquet")
    assert p0.read_bytes() == first
    assert pq.read_table(p1).column("line_no").to_pylist() == [3]


def test_file_ghi_lai_ngan_hon_van_ghi_dong_moi(lake, tmp_path):
    # #384: crawler Zalo/VietnamWorks ghi lại cả file mỗi đêm, file có thể ngắn hơn lake.
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(5)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    lines = write_redacted(f, [job(3), job(10), job(11)])

    res = bronze.export_postings(fs, root, "zalo", f, S2, NOW)

    assert (res.status, res.rows, res.skipped) == ("written", 2, 1)
    [part] = parts(root, "postings", "zalo", S2)
    table = pq.read_table(part)
    assert table.column("payload").to_pylist() == lines[1:]
    assert table.column("line_no").to_pylist() == [1, 2]


def test_file_cung_so_dong_nhung_noi_dung_moi_van_ghi(lake, tmp_path):
    # #384: 05–07/12 Zalo giữ 119 dòng nhưng là tin khác, watermark đếm dòng bỏ qua cả ngày.
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(3)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    write_redacted(f, [job(i) for i in range(3, 6)])

    res = bronze.export_postings(fs, root, "zalo", f, S2, NOW)

    assert (res.status, res.rows, res.skipped) == ("written", 3, 0)


def test_file_dung_lai_doi_thu_tu_chi_ghi_dong_chua_co(lake, tmp_path):
    # #384: TopCV dựng lại file từ SQLite, thứ tự dòng có thể đổi.
    fs, root = lake
    f = tmp_path / "redacted" / "topcv.jsonl"
    write_redacted(f, [job(i, "topcv") for i in range(4)])
    bronze.export_postings(fs, root, "topcv", f, S1, NOW)
    lines = write_redacted(f, [job(9, "topcv"), job(2, "topcv"), job(0, "topcv"), job(3, "topcv"), job(1, "topcv")])

    res = bronze.export_postings(fs, root, "topcv", f, S2, NOW)

    assert (res.status, res.rows, res.skipped) == ("written", 1, 4)
    [part] = parts(root, "postings", "topcv", S2)
    assert pq.read_table(part).column("payload").to_pylist() == [lines[0]]


def test_dong_trung_trong_cung_file_chi_ghi_mot_lan(lake, tmp_path):
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(1), job(1), job(2)])

    res = bronze.export_postings(fs, root, "zalo", f, S1, NOW)

    assert (res.rows, res.skipped) == (2, 1)
    [part] = parts(root, "postings", "zalo", S1)
    assert pq.read_table(part).column("line_no").to_pylist() == [0, 2]


def test_part_cu_cua_363_van_duoc_tinh_la_da_co(lake, tmp_path):
    # Part do bản #363 ghi (cùng schema, không có cột hash) không phải ghi lại hay backfill.
    import pyarrow as pa

    fs, root = lake
    old = [json.dumps(job(i), ensure_ascii=False) for i in range(2)]
    d = Path(root) / "bronze" / "postings" / "source=zalo" / f"snapshot_id={S1}"
    d.mkdir(parents=True)
    pq.write_table(pa.table({
        "line_no": [0, 1],
        "job_url": [job(i)["job_url"] for i in range(2)],
        "ingested_at": [NOW, NOW],
        "payload": old,
    }, schema=bronze.POSTINGS_SCHEMA), d / "part-0.parquet")
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(0), job(1), job(2)])

    res = bronze.export_postings(fs, root, "zalo", f, S2, NOW)

    assert (res.rows, res.skipped) == (1, 2)


def test_listings_ghi_seen_va_chi_ghi_lai_khi_doi(lake, tmp_path):
    fs, root = lake
    seen = tmp_path / "seen" / S1 / "topdev.json"
    seen.parent.mkdir(parents=True)
    doc = {"source": "topdev", "snapshot": S1, "listing_complete": False, "unresolved": 2,
           "error": "timeout", "job_urls": ["https://topdev.example/a", "https://topdev.example/b"]}
    seen.write_text(json.dumps(doc), encoding="utf-8")

    first = bronze.export_listing(fs, root, seen, S1, NOW)
    again = bronze.export_listing(fs, root, seen, S1, NOW)
    doc.update(listing_complete=True, error=None, job_urls=doc["job_urls"] + ["https://topdev.example/c"])
    seen.write_text(json.dumps(doc), encoding="utf-8")
    changed = bronze.export_listing(fs, root, seen, S1, NOW)

    assert (first.status, again.status, changed.status) == ("written", "up_to_date", "written")
    p0, p1 = parts(root, "listings", "topdev", S1)
    row0 = pq.read_table(p0).to_pylist()[0]
    assert row0["listing_complete"] is False
    assert row0["unresolved"] == 2
    assert row0["error"] == "timeout"
    assert row0["job_urls"] == ["https://topdev.example/a", "https://topdev.example/b"]
    assert pq.read_table(p1).to_pylist()[0]["job_urls"][-1] == "https://topdev.example/c"


def test_run_chi_doc_redacted_khong_doc_raw_va_nguon_khac_van_chay(lake, tmp_path):
    fs, root = lake
    write_redacted(tmp_path / "raw" / "itnavi.jsonl", [job(1, "itnavi")])
    zalo = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(zalo, [job(i) for i in range(3)])
    write_redacted(tmp_path / "redacted" / "topdev.jsonl", [job(i, "topdev") for i in range(2)])
    bronze.run(fs, root, S1, tmp_path / "redacted", tmp_path / "seen", NOW)
    write_redacted(zalo, [job(0)])  # zalo ghi lại còn một dòng đã có; topdev có dòng mới
    write_redacted(tmp_path / "redacted" / "topdev.jsonl", [job(i, "topdev") for i in range(3)])

    results = bronze.run(fs, root, S2, tmp_path / "redacted", tmp_path / "seen", NOW)

    by_source = {(r.dataset, r.source): r.status for r in results}
    assert by_source == {("postings", "topdev"): "written", ("postings", "zalo"): "up_to_date"}
    assert not (Path(root) / "bronze" / "postings" / "source=itnavi").exists()


def test_main_file_ghi_lai_ngan_hon_van_thoat_0_va_log_so_dong(lake, tmp_path, monkeypatch, capsys):
    fs, root = lake
    monkeypatch.setattr(bronze, "lake_from_env", lambda env=None: (fs, root))
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(3)])
    args = ["--snapshot", S1, "--redacted", str(tmp_path / "redacted"), "--seen", str(tmp_path / "seen")]
    assert bronze.main(args) == 0
    write_redacted(f, [job(0), job(7)])
    capsys.readouterr()

    assert bronze.main(["--snapshot", S2, *args[2:]]) == 0
    out = capsys.readouterr().out
    assert "zalo" in out and "written" in out and "already 1" in out


def test_main_thieu_lake_thi_thoat_1(tmp_path, monkeypatch):
    monkeypatch.delenv("HAIDO_LAKE_ENDPOINT", raising=False)
    assert bronze.main(["--snapshot", S1, "--redacted", str(tmp_path), "--seen", str(tmp_path)]) == 1


def test_duckdb_dem_theo_hive_partition(lake, tmp_path):
    duckdb = pytest.importorskip("duckdb")
    fs, root = lake
    f = tmp_path / "redacted" / "zalo.jsonl"
    write_redacted(f, [job(i) for i in range(4)])
    bronze.export_postings(fs, root, "zalo", f, S1, NOW)
    write_redacted(f, [job(i) for i in range(6)])
    bronze.export_postings(fs, root, "zalo", f, S2, NOW)
    write_redacted(tmp_path / "redacted" / "topdev.jsonl", [job(1, "topdev")])
    bronze.export_postings(fs, root, "topdev", tmp_path / "redacted" / "topdev.jsonl", S2, NOW)

    rows = duckdb.sql(
        f"SELECT source, snapshot_id::VARCHAR, count(*) FROM read_parquet('{root}/bronze/postings/*/*/*.parquet', "
        "hive_partitioning=true) GROUP BY ALL ORDER BY ALL"
    ).fetchall()

    assert rows == [("topdev", S2, 1), ("zalo", S1, 4), ("zalo", S2, 2)]


def test_lake_tu_bien_moi_truong_dung_s3():
    fs, root = bronze.lake_from_env({
        "HAIDO_LAKE_ENDPOINT": "http://lake:9000",
        "HAIDO_LAKE_BUCKET": "haido-lake",
        "HAIDO_LAKE_ACCESS_KEY": "pipeline",
        "HAIDO_LAKE_SECRET_KEY": "secret-value",
    })
    assert isinstance(fs, pafs.S3FileSystem)
    assert root == "haido-lake"
    assert fs.region == "us-east-1"


def test_lake_gs_dung_gcs_va_bucket_tu_endpoint():
    fs, root = bronze.lake_from_env({"HAIDO_LAKE_ENDPOINT": "gs://haido-data-bronze"})
    assert isinstance(fs, pafs.GcsFileSystem)
    assert root == "haido-data-bronze"


def test_thieu_endpoint_bao_loi_ro():
    with pytest.raises(bronze.LakeNotConfigured, match="HAIDO_LAKE_ENDPOINT"):
        bronze.lake_from_env({})
