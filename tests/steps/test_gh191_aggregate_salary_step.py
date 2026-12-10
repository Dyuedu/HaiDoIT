"""AD-4, AD-7 — `aggregate` ghi thước đo `salary` của `stat_posting_distributions` từ lương đã lưu ở `ingest` (#191, DEC-10 #136)."""

from tests.steps.conftest import Env, S

JD = "Yêu cầu\nPython, Docker."


def _salary_hist(env: Env, level: str = "junior") -> dict[float, int]:
    rows = env.query(
        "SELECT value, n FROM haido.stat_posting_distributions WHERE snapshot_id = :d AND role = 'backend' AND seniority = :l "
        "AND branch = 'all' AND years = 'any' AND scope = 'vn' AND measure = 'salary'",
        d=S,
        l=level,
    )
    return {r.value: r.n for r in rows}


def _seed(env: Env, scraper_db, salaries: list[str | None], *, source: str = "topcv") -> None:
    urls = []
    for i, text in enumerate(salaries):
        url = f"{source}-{i}"
        scraper_db.job(url, source, title="Junior Backend Developer", company=f"Cty {i}", location="Hà Nội", description=JD, salary=text)
        urls.append(url)
    scraper_db.day(source, S, urls)
    env.ingest()
    env.lifecycle()


def test_ad4_gh191_aggregate_ghi_phan_bo_luong_cua_o_va_bo_cum_khong_ghi_luong(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, ["12 - 18 triệu"] * 10 + ["Từ 20 triệu"] * 5 + ["Thỏa thuận"] * 4 + [None] * 3 + ["$ 500-2,000 /tháng"])
    env.aggregate()
    assert _salary_hist(env) == {15_000_000.0: 10, 20_000_000.0: 5}
    assert _salary_hist(env, "entry") == {15_000_000.0: 10, 20_000_000.0: 5}  # nhóm entry gộp junior


def test_ad4_gh191_cum_trung_lap_nhieu_nguon_lay_trung_vi_duoi_cua_thanh_vien(env: Env, scraper_db) -> None:
    for source, salary in (("topcv", "10 - 10 triệu"), ("itnavi", "20 - 20 triệu"), ("vietnamworks", "Thỏa thuận")):
        scraper_db.job(
            f"{source}-dup", source, title="Junior Backend Developer", company="Cty Trung", location="Hà Nội", description=JD, salary=salary
        )
        scraper_db.day(source, S, [f"{source}-dup"])
    env.ingest()
    env.lifecycle()
    env.aggregate()
    assert _salary_hist(env) == {10_000_000.0: 1}  # một cụm: (10, 20) -> 10 triệu; thành viên thỏa thuận không góp


def test_ad4_gh191_tin_chua_duoc_lam_moi_phien_ban_luong_khong_vao_phan_bo(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, ["12 - 18 triệu"] * 3)
    with env.write.begin() as conn:  # bảng chỉ-thêm: tắt trigger trong lúc dựng dữ kiện cũ
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts DISABLE TRIGGER USER")
        conn.exec_driver_sql("UPDATE haido.job_posting_facts SET salary_vnd_month = NULL, salary_version = NULL")
        conn.exec_driver_sql("ALTER TABLE haido.job_posting_facts ENABLE TRIGGER USER")
    env.aggregate()
    assert _salary_hist(env) == {}  # NULL là chưa có giá trị, không phải 0


def test_ad4_gh191_chay_lai_aggregate_ra_cung_hang_luong(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, ["12 - 18 triệu"] * 4 + ["Tới 30 triệu"] * 2)
    env.aggregate()
    before = _salary_hist(env)
    assert before == {15_000_000.0: 4, 27_000_000.0: 2}
    env.aggregate()
    assert _salary_hist(env) == before
    env.publish()
    assert _salary_hist(env) == before
