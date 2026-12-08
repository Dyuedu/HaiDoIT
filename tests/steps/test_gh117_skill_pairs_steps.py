"""AD-4, AD-7 — bước `aggregate` ghi `stat_skill_pairs` (#185, #117) cùng transaction với các bảng stat_* khác."""

from tests.steps.conftest import Env, S

PY_DOCKER = "Yêu cầu\nPython, Docker."
PY_SQL = "Yêu cầu\nPython, SQL."


def _seed(env: Env, scraper_db, n_docker: int, n_sql: int, *, title: str = "Junior Backend Developer") -> list[str]:
    urls = []
    for i in range(n_docker + n_sql):
        url = f"p{i}"
        scraper_db.job(
            url, "topcv", title=title, company=f"Cty {i}", location="Hà Nội", description=PY_DOCKER if i < n_docker else PY_SQL
        )
        urls.append(url)
    scraper_db.day("topcv", S, urls)
    env.ingest()
    env.lifecycle()
    return urls


def _pairs(env: Env) -> dict[tuple[str, str, str], tuple[int, int]]:
    rows = env.query("SELECT role, skill_a, skill_b, n_both, n_scanned FROM haido.stat_skill_pairs WHERE snapshot_id = :d", d=S)
    return {(r.role, r.skill_a, r.skill_b): (r.n_both, r.n_scanned) for r in rows}


def test_ad4_gh117_aggregate_ghi_cap_ky_nang_cua_o_entry_toan_quoc(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, 20, 15)
    result = env.aggregate()
    got = _pairs(env)
    assert got[("backend", "docker", "python")] == (20, 35)
    assert got[("backend", "python", "sql")] == (15, 35)
    assert ("backend", "docker", "sql") not in got  # n_both = 0: lưu thưa
    assert {role for role, _, _ in got} == {"backend"}
    assert result.skill_pairs == len(got)
    [cell] = env.query(
        "SELECT n FROM haido.stat_cells WHERE snapshot_id = :d AND role = 'backend' AND seniority = 'entry' AND years = 'any' AND scope = 'vn'",
        d=S,
    )
    assert cell.n == 35
    [(scanned,)] = env.query(
        "SELECT DISTINCT n_scanned FROM haido.stat_skill_rates WHERE snapshot_id = :d AND role = 'backend' AND seniority = 'entry' AND scope = 'vn' AND years = 'any'",
        d=S,
    )
    assert scanned == 35  # cùng mẫu số với skill-rates của ô


def test_ad17_gh117_vai_tro_duoi_30_cum_da_quet_khong_co_hang(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, 15, 14)  # 29 cụm
    env.aggregate()
    assert _pairs(env) == {}


def test_ad4_gh117_chay_lai_aggregate_ra_cung_hang_va_publish_giu_nguyen(env: Env, scraper_db) -> None:
    _seed(env, scraper_db, 20, 15)
    env.aggregate()
    before = _pairs(env)
    env.aggregate()
    assert _pairs(env) == before
    env.publish()
    assert _pairs(env) == before
