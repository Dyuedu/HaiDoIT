"""#121 (FR-22, FR-23, AD-22; DEC-14 sửa ngày 2026-12-07) — nhiều tài liệu có phân loại cho mỗi kỹ năng và `not_on_path`.

Mọi ca nạp dùng file tạm tự dựng, không đọc file nội dung thật, nên không phụ thuộc việc viết lại nội dung.
"""

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import pytest
from pydantic import ValidationError

from haido_api.schemas.learning_path import LearningPathData, PathSkill
from haido_api.schemas.market import SkillRatesData
from haido_api.stat_path import RolePath, load_paths, ready
from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import Stat

CELL = "vn.backend.entry"

OVERVIEW = {
    "title": "Git là gì",
    "url": "https://en.wikipedia.org/wiki/Git",
    "kind": "overview",
    "cost": "free",
}
LEARN = {
    "title": "Sách Pro Git",
    "url": "https://git-scm.com/book/en/v2",
    "kind": "learn",
    "cost": "free",
}
LEARN_PAID = {
    "title": "Khóa Git",
    "url": "https://www.udemy.com/course/git/",
    "kind": "learn",
    "cost": "paid",
}
PRACTICE = {
    "title": "Học nhánh Git",
    "url": "https://learngitbranching.js.org/",
    "kind": "practice",
    "cost": "free",
}
PRACTICE_PAID = {
    "title": "Lab Git",
    "url": "https://www.udemy.com/course/git-lab/",
    "kind": "practice",
    "cost": "paid",
}
DOMAINS = [
    "wikipedia.org",
    "git-scm.com",
    "udemy.com",
    "learngitbranching.js.org",
    "postgresql.org",
]


def _raw() -> dict[str, Any]:
    return copy.deepcopy(
        {
            "_note": "thử",
            "resource_domains": DOMAINS,
            "roles": {
                "backend": {
                    "topics": [{"title": "Nền tảng", "choose_one": False, "skills": ["git", "sql"]}],
                    "skills": [
                        {
                            "skill": "git", "requires": [], "foundation": False, "blurb": "Quản lý phiên bản.",
                            "resources": [OVERVIEW, LEARN, PRACTICE],
                        },
                        {
                            "skill": "sql", "requires": [], "foundation": False, "blurb": "Truy vấn dữ liệu.",
                            "resources": [
                                {"title": "Tutorial", "url": "https://www.postgresql.org/docs/current/tutorial-sql.html",
                                 "kind": "learn", "cost": "free"},
                                {"title": "Bài tập", "url": "https://learngitbranching.js.org/sql", "kind": "practice",
                                 "cost": "free"},
                            ],
                        },
                    ],
                }
            },
        }
    )  # fmt: skip


def _load(tmp_path: Path, raw: Any) -> dict[str, RolePath]:
    file = tmp_path / "p.json"
    file.write_text(json.dumps(raw), encoding="utf-8")
    return load_paths(file)


def _bad(
    tmp_path: Path,
    change: Callable[[dict[str, Any]], None],
    match: str = r"backend.*git",
) -> None:
    raw = _raw()
    change(raw["roles"]["backend"]["skills"][0])
    with pytest.raises(ValueError, match=match):
        _load(tmp_path, raw)


def _set(items: list[dict[str, Any]]) -> Callable[[dict[str, Any]], None]:
    return lambda node: node.__setitem__("resources", items)


def test_gh121_noi_dung_hop_le_nap_duoc_va_giu_nguyen_thu_tu(tmp_path: Path) -> None:
    node = _load(tmp_path, _raw())["backend"].nodes["git"]
    assert [r["kind"] for r in node["resources"]] == ["overview", "learn", "practice"]


def test_gh121_khoa_cu_resource_la_loi(tmp_path: Path) -> None:
    def old(node: dict[str, Any]) -> None:
        node["resource"] = {"title": "Pro Git", "url": "https://git-scm.com/book/en/v2"}

    _bad(tmp_path, old)


@pytest.mark.parametrize("count", [0, 1, 6])
def test_gh121_so_tai_lieu_ngoai_2_den_5_la_loi(tmp_path: Path, count: int) -> None:
    items = [{**LEARN, "url": f"https://git-scm.com/{i}"} for i in range(count)]
    _bad(tmp_path, _set(items))


@pytest.mark.parametrize("count", [2, 5])
def test_gh121_so_tai_lieu_bien_2_va_5_nap_duoc(tmp_path: Path, count: int) -> None:
    items = [{**LEARN, "url": f"https://git-scm.com/{i}"} for i in range(count)]
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["resources"] = items
    assert len(_load(tmp_path, raw)["backend"].nodes["git"]["resources"]) == count


@pytest.mark.parametrize("value", [None, "x", {}, 3])
def test_gh121_resources_khong_phai_list_la_loi(tmp_path: Path, value: object) -> None:
    _bad(tmp_path, lambda node: node.__setitem__("resources", value))


@pytest.mark.parametrize("title", ["", "   ", None, 5])
def test_gh121_tieu_de_rong_la_loi(tmp_path: Path, title: object) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "title": title}]))


@pytest.mark.parametrize(
    "url",
    [
        "http://git-scm.com/book",
        "",
        "https://",
        "https:// ",
        None,
        "ftp://git-scm.com",
        7,
    ],
)
def test_gh121_url_khong_phai_https_co_ten_mien_la_loi(
    tmp_path: Path, url: object
) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "url": url}]))


@pytest.mark.parametrize("kind", ["video", "", None, "Learn"])
def test_gh121_kind_ngoai_tap_la_loi(tmp_path: Path, kind: object) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "kind": kind}]))


@pytest.mark.parametrize("cost", ["freemium", "", None, "Free"])
def test_gh121_cost_ngoai_tap_la_loi(tmp_path: Path, cost: object) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "cost": cost}]))


def test_gh121_khoa_thua_trong_tai_lieu_la_loi(tmp_path: Path) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "note": "ghi chú"}]))


def test_gh121_thieu_khoa_trong_tai_lieu_la_loi(tmp_path: Path) -> None:
    _bad(tmp_path, _set([OVERVIEW, {k: v for k, v in LEARN.items() if k != "cost"}]))


def test_gh121_tai_lieu_khong_phai_object_la_loi(tmp_path: Path) -> None:
    _bad(tmp_path, _set([OVERVIEW, "https://git-scm.com/book/en/v2"]))  # type: ignore[list-item]


def test_gh121_url_trung_trong_mot_ky_nang_la_loi(tmp_path: Path) -> None:
    _bad(tmp_path, _set([LEARN, {**PRACTICE, "url": LEARN["url"]}]))


def test_gh121_cung_url_o_hai_ky_nang_khac_nhau_la_duoc(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend"]["skills"][1]["resources"] = [LEARN, PRACTICE]
    assert set(_load(tmp_path, raw)["backend"].nodes) == {"git", "sql"}


def test_gh121_phai_co_it_nhat_mot_learn_mien_phi(tmp_path: Path) -> None:
    for items in ([OVERVIEW, PRACTICE], [OVERVIEW, LEARN_PAID], [LEARN_PAID, PRACTICE]):
        _bad(tmp_path, _set(items))


def test_gh121_learn_tra_phi_kem_learn_mien_phi_nap_duoc(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["resources"] = [LEARN, LEARN_PAID]
    assert (
        _load(tmp_path, raw)["backend"].nodes["git"]["resources"][1]["cost"] == "paid"
    )


def test_gh121_toi_da_mot_overview(tmp_path: Path) -> None:
    other = {**OVERVIEW, "url": "https://en.wikipedia.org/wiki/Version_control"}
    _bad(tmp_path, _set([OVERVIEW, other, LEARN]))


def test_gh121_thu_tu_theo_kind_overview_learn_practice(tmp_path: Path) -> None:
    for items in ([LEARN, OVERVIEW], [PRACTICE, LEARN], [OVERVIEW, PRACTICE, LEARN]):
        _bad(tmp_path, _set(items))


def test_gh121_cung_kind_mien_phi_truoc_tra_phi(tmp_path: Path) -> None:
    _bad(tmp_path, _set([LEARN_PAID, LEARN_other()]))
    _bad(tmp_path, _set([LEARN, PRACTICE_PAID, PRACTICE]))


def LEARN_other() -> dict[str, Any]:
    return {**LEARN, "url": "https://git-scm.com/docs"}


def test_gh121_cung_kind_mien_phi_truoc_tra_phi_nap_duoc(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["resources"] = [
        LEARN,
        LEARN_PAID,
        PRACTICE,
        PRACTICE_PAID,
    ]
    assert len(_load(tmp_path, raw)["backend"].nodes["git"]["resources"]) == 4


def test_gh121_ten_mien_phu_cua_domain_duoc_chap_nhan(tmp_path: Path) -> None:
    raw = _raw()
    raw["resource_domains"] = [
        "git-scm.com",
        "python.org",
        "wikipedia.org",
        "udemy.com",
        "learngitbranching.js.org",
        "postgresql.org",
    ]
    raw["roles"]["backend"]["skills"][0]["resources"] = [
        {**LEARN, "url": "https://docs.python.org/3/tutorial/"},
        PRACTICE,
    ]
    assert "git" in _load(tmp_path, raw)["backend"].nodes


@pytest.mark.parametrize(
    "host", ["evilpython.org", "python.org.evil.com", "notpython.org", "python.org.vn"]
)
def test_gh121_ten_mien_chi_trung_duoi_chuoi_la_loi(tmp_path: Path, host: str) -> None:
    raw = _raw()
    raw["resource_domains"] = [*DOMAINS, "python.org"]
    raw["roles"]["backend"]["skills"][0]["resources"] = [
        {**LEARN, "url": f"https://{host}/x"},
        PRACTICE,
    ]
    with pytest.raises(ValueError, match=rf"backend.*git.*{host}"):
        _load(tmp_path, raw)


def test_gh121_ten_mien_ngoai_danh_sach_la_loi(tmp_path: Path) -> None:
    _bad(
        tmp_path,
        _set([{**LEARN, "url": "https://khong-co.example.org/x"}, PRACTICE]),
        r"backend.*git.*khong-co",
    )


@pytest.mark.parametrize(
    "domains",
    [
        None,
        [],
        "x",
        [1],
        ["Git-SCM.com"],
        ["a.com", "a.com"],
        [""],
        ["https://a.com"],
        ["a.com/x"],
    ],
)
def test_gh121_resource_domains_sai_la_loi(tmp_path: Path, domains: object) -> None:
    raw = _raw()
    raw["resource_domains"] = domains
    with pytest.raises(ValueError, match="resource_domains"):
        _load(tmp_path, raw)


def test_gh121_thieu_resource_domains_la_loi(tmp_path: Path) -> None:
    raw = _raw()
    del raw["resource_domains"]
    with pytest.raises(ValueError, match="resource_domains"):
        _load(tmp_path, raw)


def test_gh121_khoa_cap_tren_la_loi(tmp_path: Path) -> None:
    raw = _raw()
    raw["extra"] = 1
    with pytest.raises(ValueError, match="extra"):
        _load(tmp_path, raw)


def test_gh121_khong_nap_nua_voi(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend2"] = copy.deepcopy(raw["roles"]["backend"])
    raw["roles"]["backend2"]["skills"][1]["resources"] = [LEARN]
    with pytest.raises(ValueError, match=r"backend2.*sql"):
        _load(tmp_path, raw)


# --- API schema ---


def _skill(resources: list[dict[str, Any]], **over: Any) -> dict[str, Any]:
    base = {
        "skill": "git",
        "rate": Stat(value=0.5, kind=MeasureKind.SKILL_RATE, display=DisplayState.SHOWN, cell_id=CELL).model_dump(mode="json"),
        "group": "core", "foundation_for": [], "prerequisite_for": [], "have": False, "blurb": "Một câu.",
        "resources": resources,
    }  # fmt: skip
    return {**base, **over}


def test_gh121_schema_nhan_2_den_5_tai_lieu_dung_thu_tu() -> None:
    skill = PathSkill.model_validate(_skill([OVERVIEW, LEARN, PRACTICE]))
    assert [(r.kind.value, r.cost.value) for r in skill.resources] == [
        ("overview", "free"), ("learn", "free"), ("practice", "free"),
    ]  # fmt: skip


@pytest.mark.parametrize(
    "items",
    [
        [LEARN],
        [LEARN] * 6,
        [LEARN, PRACTICE_PAID, PRACTICE],
        [LEARN, OVERVIEW],
        [OVERVIEW, {**OVERVIEW, "url": "https://en.wikipedia.org/wiki/X"}, LEARN],
        [OVERVIEW, PRACTICE],
        [LEARN, {**PRACTICE, "url": LEARN["url"]}],
        [OVERVIEW, {**LEARN, "kind": "video"}],
        [OVERVIEW, {**LEARN, "cost": "freemium"}],
        [OVERVIEW, {**LEARN, "url": "http://git-scm.com"}],
        [OVERVIEW, {**LEARN, "extra": 1}],
    ],
)
def test_gh121_schema_tu_choi_tai_lieu_sai(items: list[dict[str, Any]]) -> None:
    with pytest.raises(ValidationError):
        PathSkill.model_validate(_skill(items))


def test_gh121_schema_tu_choi_khoa_cu_resource() -> None:
    data = _skill([OVERVIEW, LEARN])
    data["resource"] = {"title": "t", "url": "https://git-scm.com"}
    with pytest.raises(ValidationError):
        PathSkill.model_validate(data)


def _path(not_on_path: list[str], skills: list[str] | None = None) -> dict[str, Any]:
    codes = skills or ["git"]
    return {
        "role": "backend", "level": "entry", "status": "ready", "cell_id": CELL, "entry_cell_id": CELL,
        "stages": [{"stage": 1, "title": "Nền tảng", "choose_one": False,
                    "skills": [_skill([OVERVIEW, LEARN], skill=c) for c in codes]}],
        "current_stage": 1, "have_on_path": 0, "path_size": len(codes), "have_ignored": [], "not_on_path": not_on_path,
    }  # fmt: skip


def test_gh121_schema_not_on_path_hop_le() -> None:
    assert LearningPathData.model_validate(_path(["java", "python"])).not_on_path == [
        "java",
        "python",
    ]


def test_gh121_schema_not_on_path_thieu_la_loi() -> None:
    data = _path([])
    del data["not_on_path"]
    with pytest.raises(ValidationError):
        LearningPathData.model_validate(data)


def test_gh121_schema_not_on_path_trung_la_loi() -> None:
    with pytest.raises(ValidationError, match="java"):
        LearningPathData.model_validate(_path(["java", "java"]))


def test_gh121_schema_not_on_path_co_tren_lo_trinh_la_loi() -> None:
    with pytest.raises(ValidationError, match="git"):
        LearningPathData.model_validate(_path(["java", "git"]))


def test_gh121_schema_not_on_path_sai_dinh_dang_ma_la_loi() -> None:
    with pytest.raises(ValidationError):
        LearningPathData.model_validate(_path(["Khong Hop Le"]))


def test_gh121_schema_not_ready_co_not_on_path_la_loi() -> None:
    data = {
        "role": "backend", "level": "entry", "status": "not_ready", "cell_id": None, "entry_cell_id": CELL, "stages": [],
        "current_stage": None, "have_on_path": 0, "path_size": 0, "have_ignored": [], "not_on_path": ["java"],
    }  # fmt: skip
    with pytest.raises(ValidationError, match="not_ready"):
        LearningPathData.model_validate(data)


# --- not_on_path từ phép ghép ---


def _rows(spec: list[tuple[str, float | None, str | None]]) -> SkillRatesData:
    from haido_api.schemas.market import SkillRateRow

    rows = [
        SkillRateRow(
            skill=code,
            rate=Stat(
                value=value, kind=MeasureKind.SKILL_RATE, cell_id=CELL,
                display=DisplayState.NULL_DATA if value is None else DisplayState.SHOWN,
            ),
            group=group,
        )
        for code, value, group in spec
    ]  # fmt: skip
    hidden = all(r.group is None for r in rows)
    core = sum(r.group == "core" for r in rows)
    return SkillRatesData(
        role="backend", level="entry", cell_id=CELL, rows=rows,
        core_size=None if hidden else core, have_core=None if hidden else 0,
    )  # fmt: skip


def _ready(
    tmp_path: Path, spec: list[tuple[str, float | None, str | None]]
) -> LearningPathData:
    path = _load(tmp_path, _raw())["backend"]
    rates = _rows(spec)
    raw_rates = {code: (value or 0.1) for code, value, _ in spec}
    data = ready(
        role="backend",
        level="entry",
        have=[],
        path=path,
        rates=rates,
        raw_rates=raw_rates,
        entry_cell_id=CELL,
    )
    assert data is not None
    return data


def test_gh121_not_on_path_core_truoc_common_roi_ty_le_giam_roi_ma(
    tmp_path: Path,
) -> None:
    spec = [
        ("git", 0.9, "core"), ("sql", 0.8, "core"),
        ("redis", 0.3, "common"), ("python", 0.6, "core"), ("linux", 0.3, "common"),
        ("java", 0.6, "core"), ("docker", 0.1, "company_specific"), ("kafka", 0.4, "common"),
    ]  # fmt: skip
    data = _ready(tmp_path, spec)
    # core: java và python cùng 0.6 -> mã A-Z; common: kafka 0.4 rồi linux và redis cùng 0.3; company_specific bị bỏ
    assert data.not_on_path == ["java", "python", "kafka", "linux", "redis"]
    assert {s.skill for st in data.stages for s in st.skills} == {"git", "sql"}


def test_gh121_not_on_path_rong_khi_moi_nut_deu_co_hoac_chi_con_company_specific(
    tmp_path: Path,
) -> None:
    spec = [
        ("git", 0.9, "core"),
        ("sql", 0.8, "common"),
        ("docker", 0.1, "company_specific"),
    ]
    assert _ready(tmp_path, spec).not_on_path == []


def test_gh121_not_on_path_rong_khi_o_bi_an(tmp_path: Path) -> None:
    spec = [("git", None, None), ("sql", None, None), ("java", None, None)]
    assert _ready(tmp_path, spec).not_on_path == []


def test_gh121_not_ready_co_not_on_path_rong() -> None:
    from haido_api.stat_path import not_ready

    assert (
        not_ready(
            role="backend", level="entry", have=[], entry_cell_id=CELL
        ).not_on_path
        == []
    )


# --- bản giả và API ---


def _fake_client() -> Any:
    from fastapi.testclient import TestClient

    from haido_api.main import app

    return TestClient(app)


@pytest.mark.parametrize("role", ["backend", "data_engineer"])
def test_gh121_ban_gia_not_on_path_khop_skill_rates_cung_o(role: str) -> None:
    client = _fake_client()
    path = client.get(
        "/api/v1/learning-path", params={"role": role, "level": "entry"}
    ).json()["data"]
    rates = client.get(
        "/api/v1/skill-rates", params={"role": role, "level": "entry"}
    ).json()["data"]
    on_path = {s["skill"] for st in path["stages"] for s in st["skills"]}
    rows = [
        r
        for r in rates["rows"]
        if r["group"] in ("core", "common") and r["skill"] not in on_path
    ]
    rows.sort(
        key=lambda r: (r["group"] != "core", -(r["rate"]["value"] or 0), r["skill"])
    )
    assert path["not_on_path"] == [r["skill"] for r in rows]


def test_gh121_ban_gia_moi_ky_nang_co_tai_lieu_phan_loai() -> None:
    path = (
        _fake_client()
        .get("/api/v1/learning-path", params={"role": "backend", "level": "entry"})
        .json()["data"]
    )
    for st in path["stages"]:
        for skill in st["skills"]:
            assert "resource" not in skill
            assert 2 <= len(skill["resources"]) <= 5
            assert any(
                r["kind"] == "learn" and r["cost"] == "free" for r in skill["resources"]
            )


# --- Luật URL dùng chung (review 2026-12-07) ---

BAD_URLS = [
    "https://git-scm.com\\evil.com/x",
    "https://git-scm.com@evil.com/x",
    "https://user:pw@git-scm.com/x",
    "https://git-scm.com:8443/x",
    "https://git-scm.com:443/x",
    "https://git-scm.com/a b",
    "https://git-scm.com/a\tb",
    "https://git-scm.com/a\\b",
]


@pytest.mark.parametrize("url", BAD_URLS)
def test_gh121_loader_url_co_ky_tu_cam_hay_cong_la_loi(tmp_path: Path, url: str) -> None:
    _bad(tmp_path, _set([OVERVIEW, {**LEARN, "url": url}]))


@pytest.mark.parametrize("url", BAD_URLS)
def test_gh121_schema_url_co_ky_tu_cam_hay_cong_la_loi(url: str) -> None:
    with pytest.raises(ValidationError):
        PathSkill.model_validate(_skill([OVERVIEW, {**LEARN, "url": url}]))


DUPLICATES = [
    "https://GIT-SCM.com/book/en/v2",
    "https://git-scm.com/book/en/v2/",
    "https://git-scm.com/book/en/v2#chapter-1",
    "https://Git-Scm.com/book/en/v2/#x",
]


@pytest.mark.parametrize("url", DUPLICATES)
def test_gh121_loader_url_trung_sau_chuan_hoa_la_loi(tmp_path: Path, url: str) -> None:
    _bad(tmp_path, _set([OVERVIEW, LEARN, {**PRACTICE, "url": url}]), r"backend.*git.*trùng")


@pytest.mark.parametrize("url", DUPLICATES)
def test_gh121_schema_url_trung_sau_chuan_hoa_la_loi(url: str) -> None:
    with pytest.raises(ValidationError, match="trùng"):
        PathSkill.model_validate(_skill([OVERVIEW, LEARN, {**PRACTICE, "url": url}]))


def test_gh121_url_khac_query_khong_trung_va_fragment_duoc_giu(tmp_path: Path) -> None:
    raw = _raw()
    raw["roles"]["backend"]["skills"][0]["resources"] = [
        {**LEARN, "url": "https://git-scm.com/book?a=1#intro"},
        {**PRACTICE, "url": "https://git-scm.com/book?a=2#intro"},
    ]
    urls = [r["url"] for r in _load(tmp_path, raw)["backend"].nodes["git"]["resources"]]
    assert urls[0].endswith("#intro")
    PathSkill.model_validate(_skill([OVERVIEW, {**LEARN, "url": urls[0]}, {**PRACTICE, "url": urls[1]}]))


@pytest.mark.parametrize(
    "domain",
    ["github.io", "gitlab.io", "herokuapp.com", "js.org", "netlify.app", "vercel.app", "pages.dev", "blogspot.com",
     "web.app", "firebaseapp.com", "or.jp", "go.jp", "co.jp", "com.vn", "co.uk", "ac.uk", "gov.vn", "edu.vn", "net.au", "org.uk"],
)  # fmt: skip
def test_gh121_resource_domains_hau_to_dung_chung_la_loi(tmp_path: Path, domain: str) -> None:
    raw = _raw()
    raw["resource_domains"] = [*DOMAINS, domain]
    with pytest.raises(ValueError, match=rf"resource_domains.*{domain}"):
        _load(tmp_path, raw)


@pytest.mark.parametrize(
    "domain", ["google.github.io", "the-internet.herokuapp.com", "www3.nhk.or.jp", "www.irodori.jpf.go.jp", "bbc.co.uk", "co.example.com", "vn.com.vn"]
)  # fmt: skip
def test_gh121_resource_domains_ten_mien_cu_the_nap_duoc(tmp_path: Path, domain: str) -> None:
    raw = _raw()
    raw["resource_domains"] = [*DOMAINS, domain]
    assert "backend" in _load(tmp_path, raw)


def test_gh121_resource_domains_trong_file_that_khong_co_hau_to_dung_chung() -> None:
    from haido_api.stat_path import PATH_FILE
    from haido_core.domain.resource_url import domain_problem

    domains = json.loads(PATH_FILE.read_text(encoding="utf-8"))["resource_domains"]
    assert [d for d in domains if domain_problem(d)] == []
    paths = json.loads(PATH_FILE.read_text(encoding="utf-8"))["roles"]
    used = {
        (urlsplit(r["url"]).hostname or "")
        for role in paths.values()
        for node in role["skills"]
        for r in node["resources"]
    }
    # mỗi mục đều có ít nhất một URL dùng nó (khớp chính nó hay tên miền phụ)
    unused = [d for d in domains if not any(h == d or h.endswith("." + d) for h in used)]
    assert unused == []


# --- not_on_path là phần nội dung chưa phủ, trừ kỹ năng người dùng đã có ---


def test_gh121_not_on_path_tru_ky_nang_da_co_o_luong_stat(tmp_path: Path) -> None:
    path = _load(tmp_path, _raw())["backend"]
    spec = [("git", 0.9, "core"), ("java", 0.7, "core"), ("python", 0.6, "core"), ("redis", 0.3, "common")]
    data = ready(
        role="backend", level="entry", have=["python", "git"], path=path, rates=_rows(spec),
        raw_rates={c: v or 0.1 for c, v, _ in spec}, entry_cell_id=CELL,
    )  # fmt: skip
    assert data is not None
    # git có trên lộ trình; python người dùng đã có nên không báo thiếu; java và redis thì có
    assert data.not_on_path == ["java", "redis"]


def test_gh121_ban_gia_thieu_nut_thi_not_on_path_khong_rong_va_dung_thu_tu(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from haido_api.fake_market import FakeMarket
    from haido_api.main import create_app

    fixture = json.loads((Path(__file__).parents[2] / "haido_api" / "fixtures" / "fake_learning_path.json").read_text(encoding="utf-8"))
    role = fixture["roles"]["backend"]
    removed = {"mysql", "redis"}
    role["skills"] = [n for n in role["skills"] if n["skill"] not in removed]
    for node in role["skills"]:
        node["requires"] = [c for c in node["requires"] if c not in removed]
    for topic in role["topics"]:
        topic["skills"] = [c for c in topic["skills"] if c not in removed]
    role["topics"] = [t for t in role["topics"] if t["skills"]]
    file = tmp_path / "fake.json"
    file.write_text(json.dumps(fixture), encoding="utf-8")
    fake = FakeMarket(learning_path_fixture=file)
    client = TestClient(create_app({"city_shares": fake, "skill_rates": fake, "newcomer_roles": fake,
                                    "learning_path": fake, "skill_roles": fake, "posting_check": fake, "city_detail": fake}))  # fmt: skip
    data = client.get("/api/v1/learning-path", params={"role": "backend", "level": "entry"}).json()["data"]
    rows = FakeMarket().skill_rates(role="backend", level="entry").data.rows
    common = sorted((r for r in rows if r.skill in removed), key=lambda r: (-(r.rate.value or 0), r.skill))
    assert [r.group for r in common] == ["common", "common"]
    assert data["not_on_path"] == [r.skill for r in common]  # cùng nhóm common: tỷ lệ giảm dần rồi mã A-Z
    # web/tests/gh121-tai-lieu-lo-trinh.test.tsx dựng màn từ đúng response này (fixture chép lại, AD-17)
    web = Path(__file__).parents[2] / "web" / "tests" / "fixtures" / "learning-path-backend.not-on-path.json"
    assert client.get("/api/v1/learning-path", params={"role": "backend", "level": "entry"}).json() == json.loads(
        web.read_text(encoding="utf-8")
    )


def test_gh121_orm_khong_nam_trong_chu_de_chon_mot_cua_framework_may_chu() -> None:
    """Hibernate và Entity Framework là ORM học thêm sau khi có framework, không phải lựa chọn thay thế cho nhau."""
    from haido_api.stat_path import PATH_FILE

    topics = json.loads(PATH_FILE.read_text(encoding="utf-8"))["roles"]["backend"]["topics"]
    by_skill = {code: t for t in topics for code in t["skills"]}
    for orm in ("hibernate", "entity_framework"):
        assert by_skill[orm]["choose_one"] is False, orm
        assert by_skill[orm]["title"] == "ORM và truy cập dữ liệu"
    framework = next(t for t in topics if t["title"] == "Framework phía máy chủ")
    assert framework["choose_one"] is True
    assert not {"hibernate", "entity_framework"} & set(framework["skills"])
    titles = [t["title"] for t in topics]
    assert titles.index("ORM và truy cập dữ liệu") == titles.index("Framework phía máy chủ") + 1
