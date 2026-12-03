"""AD-7 cho #164 — bốn số kiểu làm việc chỉ được tính ở bước aggregate; API chỉ đọc cột, không đếm."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLUMN = re.compile(r"\b(remote_n|hybrid_n|onsite_n|unstated_n)\b")
# Nơi được nhắc: tính (domain + step), ghi (store, bảng, migration).
ALLOWED = {
    "haido_core/domain/aggregate.py",
    "haido_core/steps/aggregate.py",
    "haido_core/db/snapshot_store.py",
    "haido_core/db/tables.py",
    "haido_core/db/migrations/versions/0011_haido_work_model.py",
    "haido_api/city_detail_read.py",  # #181: một hàm đọc bốn cột đã ghi, không đếm tin
}


def test_gh164_ad7_khong_tinh_bon_so_ngoai_buoc_aggregate() -> None:
    offenders = []
    for folder in ("haido_core", "haido_api", "haido_pipeline"):
        for path in (ROOT / folder).rglob("*.py"):
            rel = path.relative_to(ROOT).as_posix()
            if rel not in ALLOWED and COLUMN.search(path.read_text(encoding="utf-8")):
                offenders.append(rel)
    assert offenders == []


def test_gh164_ad7_api_khong_dem_tren_work_model_cua_tin() -> None:
    offenders = []
    for path in (ROOT / "haido_api").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        if re.search(r"job_posting_facts[^\n]*work_model|work_model[^\n]*job_posting_facts", text):
            offenders.append(path.relative_to(ROOT).as_posix())
    assert offenders == []


AGGREGATE = re.compile(r"\b(sum|count)\s*\(|group\s+by", re.IGNORECASE)


def test_gh164_ad7_api_khong_cong_dem_hay_group_by_canh_bon_cot_kieu_lam_viec() -> None:
    offenders = []
    for path in (ROOT / "haido_api").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for m in COLUMN.finditer(text):
            if AGGREGATE.search(text[max(0, m.start() - 160) : m.end() + 160]):
                offenders.append(path.relative_to(ROOT).as_posix())
                break
    assert offenders == []


def test_gh164_ad7_chi_mot_ham_doc_bon_cot_o_api() -> None:
    names = [p.relative_to(ROOT).as_posix() for p in (ROOT / "haido_api").rglob("*.py") if COLUMN.search(p.read_text(encoding="utf-8"))]
    assert names == ["haido_api/city_detail_read.py"]
