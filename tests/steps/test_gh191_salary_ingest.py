"""AD-4, AD-10, AD-11 — `ingest` lưu lương đã giải của tin và phiên bản bộ giải (#191, DEC-10 #136); chỉ số, không có chữ lương."""

import dataclasses
import json

from sqlalchemy import text

from haido_core.steps.ingest import ingest_snapshot
from tests.steps.conftest import Env, S

S2 = "2026-11-04"


def _facts(env: Env) -> dict[str, list[tuple[str, int | None, str | None]]]:
    out: dict[str, list[tuple[str, int | None, str | None]]] = {}
    for url, day, value, version in env.query(
        "SELECT p.source_url, f.snapshot_id, f.salary_vnd_month, f.salary_version FROM haido.job_posting_facts f "
        "JOIN haido.job_postings p ON p.id = f.posting_id ORDER BY p.source_url, f.snapshot_id"
    ):
        out.setdefault(url, []).append((str(day), value, version))
    return out


def _lam_nhu_du_kien_cu(env: Env) -> None:
    """Dựng dữ kiện trước 0019: bảng chỉ-thêm có trigger chặn UPDATE, nên tắt trigger trong lúc dựng."""
    with env.write.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts DISABLE TRIGGER USER")
        conn.exec_driver_sql("UPDATE haido.job_posting_facts SET salary_vnd_month = NULL, salary_version = NULL")
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts ENABLE TRIGGER USER")


def _seed(scraper_db) -> None:
    scraper_db.job("u1", "topcv", title="Backend Developer", location="Hà Nội", salary="12 - 18 triệu")
    scraper_db.job("u2", "topcv", title="Backend Developer", location="Hà Nội", salary="Thỏa thuận")
    scraper_db.job("u3", "vietnamworks", title="Backend Developer", location="Hà Nội", salary="$ 500-2,000 /tháng")
    scraper_db.job("u4", "itviec", title="Backend Developer", location="Hà Nội", salary=None)
    scraper_db.day("topcv", S, ["u1", "u2"])
    scraper_db.day("vietnamworks", S, ["u3"])
    scraper_db.day("itviec", S, ["u4"])


def test_ad4_gh191_ingest_luu_gia_tri_va_phien_ban_bo_giai(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    version = env.rules.salary.version
    assert _facts(env) == {
        "u1": [(S, 15_000_000, version)],
        "u2": [(S, None, version)],  # thỏa thuận: không có giá trị nhưng đã giải
        "u3": [(S, None, version)],  # USD: chưa có tỷ giá (#104)
        "u4": [(S, None, version)],  # nguồn không có lương
    }


def test_ad11_gh191_kho_chi_nhan_so_da_giai_khong_co_chu_luong(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    with env.write.connect() as conn:
        rows = conn.execute(text("SELECT row_to_json(f)::text FROM haido.job_posting_facts f")).scalars().all()
    dumped = " ".join(rows)
    for fragment in ("12 - 18", "triệu", "Thỏa thuận", "500-2,000", "/tháng"):
        assert fragment not in dumped, fragment
    assert all("salary" not in k or k in {"salary_vnd_month", "salary_version"} for r in rows for k in json.loads(r))


def test_ad4_gh191_ingest_chay_lai_khong_them_phien_ban(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    before = env.count("job_posting_facts")
    assert env.ingest().facts_added == 0
    assert env.count("job_posting_facts") == before


def test_ad4_gh191_tin_doi_chu_luong_o_nguon_thi_them_phien_ban_moi(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    scraper_db.job("u1", "topcv", title="Backend Developer", location="Hà Nội", salary="Tới 30 triệu")
    scraper_db.day("topcv", S2, ["u1", "u2"])
    env.ingest(S2)
    version = env.rules.salary.version
    assert _facts(env)["u1"] == [(S, 15_000_000, version), (S2, 27_000_000, version)]


def test_ad4_gh191_duong_lam_moi_tin_cu_trong_cua_so_co_gia_tri_sau_mot_lan_ingest(env: Env, scraper_db) -> None:
    """Dữ kiện cũ (trước migration 0019) có `salary_version` NULL: một lượt ingest kế tiếp phải điền cả tin không còn thấy ở lượt đó."""
    _seed(scraper_db)
    env.ingest()
    _lam_nhu_du_kien_cu(env)  # mô phỏng hàng tạo trước 0019
    scraper_db.day("topcv", S2, ["u2"])  # u1 (có lương), u3, u4 không có quan sát ở S2 nhưng còn trong cửa sổ 60 ngày
    result = env.ingest(S2)
    version = env.rules.salary.version
    facts = _facts(env)
    assert facts["u1"] == [(S, None, None), (S2, 15_000_000, version)]
    assert facts["u3"][-1] == (S2, None, version)
    assert all(rows[-1][2] == version for rows in facts.values())  # mọi tin trong cửa sổ đã mang phiên bản mới
    assert result.facts_added == 4
    assert env.ingest(S2).facts_added == 0  # lượt sau không làm lại


def test_ad10_gh191_doi_phien_ban_bo_giai_thi_ingest_ke_tiep_giai_lai_tin_trong_cua_so(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    newer = dataclasses.replace(env.rules, salary=dataclasses.replace(env.rules.salary, upto_factor=0.8, version="salary-2"))
    scraper_db.job("u1", "topcv", title="Backend Developer", location="Hà Nội", salary="Tới 30 triệu")
    scraper_db.day("topcv", S2, ["u1"])
    ingest_snapshot(S2, reader=env.reader, engine=env.write, rules=newer)
    facts = _facts(env)
    assert facts["u1"][-1] == (S2, 24_000_000, "salary-2")  # tin quan sát ở S2: giải bằng bộ mới
    assert facts["u2"][-1] == (S2, None, "salary-2")  # tin không quan sát ở S2: được làm mới
    assert ingest_snapshot(S2, reader=env.reader, engine=env.write, rules=newer).facts_added == 0


def test_ad4_gh191_tin_het_o_bang_scraper_van_giu_dong_cu_khong_loi(env: Env, scraper_db) -> None:
    _seed(scraper_db)
    env.ingest()
    _lam_nhu_du_kien_cu(env)
    with env.write.begin() as conn:
        conn.execute(text("DELETE FROM public.job_observations WHERE job_url = 'u1'"))
        conn.execute(text("DELETE FROM public.jobs WHERE job_url = 'u1'"))
    scraper_db.day("topcv", S2, ["u2"])
    env.ingest(S2)
    assert _facts(env)["u1"] == [(S, None, None)]


def test_ad4_gh191_ke_hoach_thuan_khong_doc_tep_cau_hinh_luong_phai_duoc_truyen_vao() -> None:
    """`plan_ingest` và `FactLabeler` nhận cấu hình lương tường minh; thiếu là lỗi, không tự đọc `config/rules.toml`."""
    from datetime import date

    import pytest

    from haido_core.config import load_classify_config, load_rules
    from haido_core.steps.ingest import FactLabeler, plan_ingest
    from tests.steps.test_ad4_ingest import _data

    rules = load_rules()
    with pytest.raises(TypeError):
        FactLabeler(load_classify_config())  # type: ignore[call-arg]
    with pytest.raises(TypeError):
        plan_ingest(date(2026, 11, 3), _data(), rules.auto_sources)  # type: ignore[call-arg]
    assert plan_ingest(date(2026, 11, 3), _data(), rules.auto_sources, salary=rules.salary).runs
