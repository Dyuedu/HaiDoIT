"""#164 — ingest lưu `work_model` của tin; đổi `classify_version` thì phân loại lại cửa sổ; aggregate ghi bốn số mỗi ô."""

from dataclasses import replace

from haido_core.config import load_classify_config
from haido_core.steps.ingest import ingest_snapshot
from tests.steps.conftest import Env, S


def _models(env: Env) -> dict[str, str | None]:
    rows = env.query(
        "SELECT p.source_url, f.work_model FROM haido.job_posting_facts f JOIN haido.job_postings p ON p.id = f.posting_id"
    )
    return dict(rows)


def _old_facts(env: Env, scope: str) -> None:
    """Dựng dữ kiện cũ (work_model NULL). Bảng chỉ-thêm có trigger chặn UPDATE: tắt trong lúc dựng."""
    with env.write.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts DISABLE TRIGGER USER")
        conn.exec_driver_sql(f"UPDATE haido.job_posting_facts SET work_model = NULL {scope}")
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts ENABLE TRIGGER USER")


def _seed(env: Env, scraper_db) -> None:
    scraper_db.job("it-office", "itviec", title="Backend Developer", location="Hà Nội", work_model="At office",
                   description="Làm việc từ xa hoàn toàn")  # trường có cấu trúc thắng chữ
    scraper_db.job("it-hybrid", "itviec", title="Backend Developer", location="Hà Nội", work_model="Hybrid")
    scraper_db.job("tc-remote", "topcv", title="Backend Developer", location="Hà Nội", description="Fully remote")
    scraper_db.job("tc-both", "topcv", title="Backend Developer", location="Hồ Chí Minh",
                   description="Onsite hoặc WFH")
    scraper_db.job("tc-none", "topcv", title="Backend Developer", location="Hồ Chí Minh", description="Python, SQL")
    scraper_db.job("tc-benefit", "topcv", title="Backend Developer", location="Hồ Chí Minh",
                   description="Quyền lợi\nHỗ trợ làm việc từ xa khi cần")
    scraper_db.day("itviec", S, ["it-office", "it-hybrid"])
    scraper_db.day("topcv", S, ["tc-remote", "tc-both", "tc-none", "tc-benefit"])


def test_gh164_ingest_luu_kieu_lam_viec(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    assert _models(env) == {
        "it-office": "onsite", "it-hybrid": "hybrid", "tc-remote": "remote", "tc-both": "hybrid",
        "tc-none": "unstated", "tc-benefit": "unstated",
    }


def test_gh164_doi_classify_version_thi_phan_loai_lai_cua_so(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    old = replace(load_classify_config(), version="classify-cu")
    ingest_snapshot(S, reader=env.reader, engine=env.write, rules=env.rules, classify=old)
    _old_facts(env, "")  # dữ kiện của luật cũ: chưa có kiểu làm việc
    later = "2026-11-04"
    scraper_db.day("itviec", later, ["it-office"])  # các tin còn lại không thấy ở S+1 nhưng còn trong cửa sổ
    scraper_db.day("topcv", later, [])
    env.ingest(later)
    rows = dict(
        env.query(
            "SELECT p.source_url, f.work_model FROM haido.job_posting_facts f "
            "JOIN haido.job_postings p ON p.id = f.posting_id WHERE f.snapshot_id = :d",
            d=later,
        )
    )
    assert rows == {
        "it-office": "onsite", "it-hybrid": "hybrid", "tc-remote": "remote", "tc-both": "hybrid",
        "tc-none": "unstated", "tc-benefit": "unstated",
    }


def test_gh164_aggregate_bon_so_cong_bang_n_va_null_la_unstated(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    _old_facts(env, "FROM haido.job_postings p WHERE p.id = job_posting_facts.posting_id AND p.source_url = 'tc-remote'")
    env.lifecycle()
    env.aggregate()
    rows = env.query(
        "SELECT role, seniority, years, scope, n, remote_n, hybrid_n, onsite_n, unstated_n FROM haido.stat_cells "
        "WHERE snapshot_id = :d",
        d=S,
    )
    assert rows
    assert all(r.remote_n + r.hybrid_n + r.onsite_n + r.unstated_n == r.n for r in rows)
    [nation] = [r for r in rows if (r.role, r.seniority, r.years, r.scope) == ("backend", "all", "any", "vn")]
    # onsite: it-office; hybrid: it-hybrid, tc-both; unstated: tc-none, tc-benefit, tc-remote (NULL)
    assert (nation.n, nation.remote_n, nation.hybrid_n, nation.onsite_n, nation.unstated_n) == (6, 0, 2, 1, 3)
    [hanoi] = [r for r in rows if (r.role, r.seniority, r.years, r.scope) == ("backend", "all", "any", "ha_noi")]
    assert (hanoi.n, hanoi.hybrid_n, hanoi.onsite_n, hanoi.unstated_n) == (3, 1, 1, 1)


def _cell(env: Env, role: str, level: str, scope: str, day: str = S):
    [row] = env.query(
        "SELECT n, remote_n, hybrid_n, onsite_n, unstated_n FROM haido.stat_cells "
        "WHERE snapshot_id = :d AND role = :r AND seniority = :l AND scope = :s AND years = 'any'",
        d=day, r=role, l=level, s=scope,
    )  # fmt: skip
    return tuple(row)


def test_gh164_aggregate_khong_tinh_lai_kieu_lam_viec_khi_classify_version_cu(env: Env, scraper_db) -> None:
    """Kho không có JD: dữ kiện mang classify_version khác vẫn giữ work_model đã lưu (remote), NULL là unstated."""
    _seed(env, scraper_db)
    old = replace(load_classify_config(), version="classify-cu")
    ingest_snapshot(S, reader=env.reader, engine=env.write, rules=env.rules, classify=old)
    assert _models(env)["tc-remote"] == "remote"
    _old_facts(env, "FROM haido.job_postings p WHERE p.id = job_posting_facts.posting_id AND p.source_url = 'tc-none'")
    env.lifecycle()
    env.aggregate()  # phiên bản luật hiện hành khác phiên bản của dữ kiện
    n, remote, hybrid, onsite, unstated = _cell(env, "backend", "all", "vn")
    assert (n, remote, hybrid, onsite, unstated) == (6, 1, 2, 1, 2)


def test_gh164_aggregate_dem_theo_nhom_cap_entry(env: Env, scraper_db) -> None:
    scraper_db.job("e1", "itviec", title="Backend Developer", location="Hà Nội", job_level="Intern", work_model="Remote")
    scraper_db.job("e2", "itviec", title="Backend Developer", location="Hà Nội", job_level="Fresher", work_model="Hybrid")
    scraper_db.job("e3", "itviec", title="Backend Developer", location="Hà Nội", job_level="Junior", work_model="At office")
    scraper_db.job("e4", "itviec", title="Backend Developer", location="Hà Nội", job_level="Junior")
    scraper_db.job("s1", "itviec", title="Backend Developer", location="Hà Nội", job_level="Senior", work_model="Remote")
    scraper_db.day("itviec", S, ["e1", "e2", "e3", "e4", "s1"])
    env.ingest()
    env.lifecycle()
    env.aggregate()
    assert _cell(env, "backend", "entry", "vn") == (4, 1, 1, 1, 1)  # nhóm entry = intern + fresher + junior
    assert _cell(env, "backend", "entry", "ha_noi") == (4, 1, 1, 1, 1)
    assert _cell(env, "backend", "senior", "vn") == (1, 1, 0, 0, 0)
    assert _cell(env, "backend", "all", "vn") == (5, 2, 1, 1, 1)


def test_gh164_chi_doi_work_model_nguon_thi_co_dong_du_kien_moi(env: Env, scraper_db) -> None:
    """classify_version giữ nguyên, chỉ jobs.work_model đổi: work_model nằm trong FactVersion nên có hàng mới."""
    scraper_db.job("flip", "itviec", title="Backend Developer", location="Hà Nội", work_model="At office")
    scraper_db.day("itviec", S, ["flip"])
    env.ingest()
    later = "2026-11-04"
    scraper_db.job("flip", "itviec", title="Backend Developer", location="Hà Nội", work_model="Remote")
    scraper_db.day("itviec", later, ["flip"])
    env.ingest(later)
    rows = env.query(
        "SELECT f.snapshot_id::text, f.work_model, f.classify_version FROM haido.job_posting_facts f "
        "JOIN haido.job_postings p ON p.id = f.posting_id WHERE p.source_url = 'flip' ORDER BY f.snapshot_id"
    )
    assert [(r[0], r[1]) for r in rows] == [(S, "onsite"), (later, "remote")]
    assert rows[0][2] == rows[1][2]  # cùng classify_version


def test_gh164_cum_bat_dong_y_thi_gia_tri_cua_tin_dai_dien_thang(env: Env, scraper_db) -> None:
    """Cùng công ty và chức danh ở hai nguồn: itviec (hạng cao) là đại diện, nên ô đếm remote dù topcv nói onsite."""
    common = {"title": "Backend Developer", "company": "Acme", "location": "Hà Nội"}
    scraper_db.job("rep", "itviec", work_model="Remote", **common)
    scraper_db.job("dup", "topcv", description="Làm việc tại văn phòng", **common)
    scraper_db.day("itviec", S, ["rep"])
    scraper_db.day("topcv", S, ["dup"])
    env.ingest()
    env.lifecycle()
    env.aggregate()
    assert _models(env) == {"rep": "remote", "dup": "onsite"}
    assert _cell(env, "backend", "all", "vn") == (1, 1, 0, 0, 0)


def test_gh164_aggregate_ghi_du_bon_so_khong_null(env: Env, scraper_db) -> None:
    _seed(env, scraper_db)
    env.ingest()
    env.lifecycle()
    env.aggregate()
    rows = env.query("SELECT n, remote_n, hybrid_n, onsite_n, unstated_n FROM haido.stat_cells WHERE snapshot_id = :d", d=S)
    assert rows
    assert all(None not in tuple(r) and sum(r[1:]) == r[0] for r in rows)
