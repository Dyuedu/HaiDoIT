"""AD-10 — ngưỡng và danh sách nguồn đọc từ config có phiên bản (Story 1.4, #93)."""

import ast
import re
from pathlib import Path

import pytest

from haido_core.config import ConfigError, load_rules

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
AUTO = ("zalo", "itnavi", "careerlink", "vietnamworks", "momo", "topdev", "itviec", "topcv")  # #302 thêm topcv

NOTE = '[[coverage_notes]]\ncode = "n_sources"\ntext = "Dữ liệu chỉ gồm tin tuyển dụng IT đăng online trên {n} nguồn."\n'
SOURCES = '[sources]\nauto = ["a", "b"]\nexcluded = ["x"]\npriority = ["a", "b"]\n'
CITY = (
    '[labels.city]\n"Hà Nội" = "ha_noi"\n"Hồ Chí Minh" = "ho_chi_minh"\n"Đà Nẵng" = "da_nang"\n'
    '"Khác" = "other"\n"không xác định" = "unknown"\n'
)
ROLE = '[labels.role]\n"Backend" = "backend"\n"Other" = "other"\n'
LEVEL = '[labels.level]\n"Junior" = "junior"\n"không xác định" = "unknown"\n'
LEVEL_OPTIONS = 'level_options = ["entry", "junior", "unknown"]\n'
LEVEL_GROUPS = '[level_groups]\nentry = ["junior"]\n'
YEARS_OPTIONS = "years_options = [0, 1, 3]\n"
ALWAYS_CITIES = 'always_cities = ["ha_noi", "unknown"]\n'  # #285

POSTING = "[posting_match]\nweight_core = 3\nweight_common = 2\nweight_specific = 1\n"  # #230
POSTING_READ = "[posting_read]\nmax_chars = 20000\nmax_body_bytes = 131072\n"  # #230: trần của POST posting-reads (FR-26, AD-9)
POSTING_MARKET = "[posting_market]\nci_below_n = 100\n"  # #230: khoảng tin cậy 95% khi min_sample <= n < ci_below_n (FR-30, AD-26)

SALARY = '[salary]\nparser_version = "salary-1"\nupto_factor = 0.9\nmin_vnd_month = 1000000\nmax_vnd_month = 500000000\n'  # #191, DEC-10 #136

CV = f'cv_max_bytes = 5242880\ncv_types = ["{PDF}", "{DOCX}"]\n'

BASE = (
    'config_version = "t"\nwindow_days = 60\nmin_sample = 30\ntheta_version = "theta-1"\n'
    f'roles = ["backend", "other"]\n{LEVEL_OPTIONS}{YEARS_OPTIONS}{ALWAYS_CITIES}{CV}\n'
    f"{SOURCES}\n{LEVEL_GROUPS}\n{POSTING}\n{POSTING_READ}\n{POSTING_MARKET}\n{SALARY}\n{NOTE}\n{CITY}\n{ROLE}\n{LEVEL}"
)


def _write(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "rules.toml"
    path.write_text(body, encoding="utf-8")
    return path


def _base(tmp_path: Path, *, drop: str | None = None, **swap: str) -> Path:
    """File cấu hình đủ khóa; `drop` bỏ một dòng, `swap` đổi `khóa = giá trị` thành giá trị mới."""
    body = BASE
    for key, value in swap.items():
        body = re.sub(rf"^{key} = .*$", f"{key} = {value}", body, count=1, flags=re.MULTILINE)
    if drop is not None:
        body = re.sub(rf"^{drop} = .*\n", "", body, count=1, flags=re.MULTILINE)
    return _write(tmp_path, body)


def test_ad10_rules_mac_dinh_co_phien_ban_cua_so_va_tam_nguon() -> None:
    rules = load_rules()
    assert rules.config_version
    assert rules.window_days == 60
    assert rules.auto_sources == AUTO
    assert "linkedin" not in rules.auto_sources  # #302: topcv vào lượt đêm, linkedin vẫn không


def test_ad10_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    rules = load_rules(_base(tmp_path, config_version='"t-1"', window_days="30"))
    assert (rules.config_version, rules.window_days, rules.auto_sources) == ("t-1", 30, ("a", "b"))


@pytest.mark.parametrize(
    "khoa", ["config_version", "window_days", "min_sample", "theta_version", "roles"]
)
def test_ad10_thieu_khoa_thi_bao_loi_tieng_viet(tmp_path: Path, khoa: str) -> None:
    with pytest.raises(ConfigError, match="thiếu") as exc:
        load_rules(_base(tmp_path, drop=khoa))
    assert khoa in str(exc.value)


@pytest.mark.parametrize(
    ("bang", "khoa"),
    [
        (SOURCES, "sources.auto"),
        (NOTE, "coverage_notes"),
        (CITY, "labels.city"),
        (ROLE, "labels.role"),
        (LEVEL, "labels.level"),
    ],
)
def test_ad10_thieu_bang_thi_bao_loi_tieng_viet(tmp_path: Path, bang: str, khoa: str) -> None:
    with pytest.raises(ConfigError, match="thiếu") as exc:
        load_rules(_write(tmp_path, BASE.replace(bang, "")))
    assert khoa in str(exc.value)


def test_ad10_gia_tri_sai_kieu_thi_bao_loi(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="window_days"):
        load_rules(_base(tmp_path, window_days="0"))
    with pytest.raises(ConfigError, match="sources.auto"):
        load_rules(_write(tmp_path, BASE.replace('auto = ["a", "b"]', 'auto = "a"')))


@pytest.mark.parametrize(
    ("swap", "khoa"),
    [
        ({"min_sample": "0"}, "min_sample"),
        ({"min_sample": "30.5"}, "min_sample"),
        ({"theta_version": "1"}, "theta_version"),
        ({"theta_version": '""'}, "theta_version"),
        ({"roles": "[]"}, "roles"),
        ({"roles": '["backend", "backend", "other"]'}, "roles"),
        ({"roles": '["all", "backend", "other"]'}, "roles"),
        ({"roles": '["backend", "frontend"]'}, "roles"),
    ],
)
def test_ad10_nguong_va_danh_sach_vai_tro_sai_thi_bao_loi(tmp_path: Path, swap: dict[str, str], khoa: str) -> None:
    with pytest.raises(ConfigError, match=khoa):
        load_rules(_base(tmp_path, **swap))


@pytest.mark.parametrize(
    ("bang", "moi", "khoa"),
    [
        # #285: mã bắt buộc là always_cities (BASE: ha_noi, unknown); bỏ Hà Nội là lỗi.
        (CITY, CITY.replace('"Hà Nội" = "ha_noi"\n', ""), "labels.city"),
        (CITY, CITY.replace('"không xác định" = "unknown"\n', ""), "labels.city"),
        # #285: Huế là một tỉnh hợp lệ; mã sai dạng (chữ hoa) mới là lỗi.
        (CITY, CITY + '"Huế" = "Hue"\n', "labels.city"),
        (LEVEL, LEVEL.replace('"không xác định" = "unknown"\n', '"Senior" = "senior"\n'), "labels.level"),
        (CITY, CITY.replace('"Khác" = "other"', '"Khác" = "unknown"'), "labels.city"),
        (ROLE, ROLE.replace('"Other" = "other"', '"Other" = "backend"'), "labels.role"),
    ],
)
def test_ad10_bang_nhan_thieu_ma_bat_buoc_hoac_trung_ma_thi_bao_loi(
    tmp_path: Path, bang: str, moi: str, khoa: str
) -> None:
    with pytest.raises(ConfigError, match=khoa):
        load_rules(_write(tmp_path, BASE.replace(bang, moi)))


def test_ad10_file_khong_ton_tai(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="tìm thấy"):
        load_rules(tmp_path / "khong-co.toml")


def test_ad10_auto_sources_khop_voi_scraper_ingest() -> None:
    tree = ast.parse((Path(__file__).resolve().parents[2] / "scraper" / "ingest.py").read_text(encoding="utf-8"))
    values = [
        ast.literal_eval(node.value)
        for node in tree.body
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "AUTO_SOURCES" for t in node.targets)
    ]
    assert len(values) == 1
    assert load_rules().auto_sources == tuple(values[0])


# ---------------------------------------------------------------- #93: khóa mới của phép tổng hợp


def test_ad10_khoa_moi_cua_tong_hop_thanh_pho() -> None:
    rules = load_rules()
    assert (rules.min_sample, rules.theta_core, rules.theta_common) == (30, 0.3, 0.1)
    assert rules.roles == (
        "embedded", "ai_ml", "data_scientist", "data_engineer", "data_analyst", "qa", "devops", "security", "it_infra",
        "mobile", "frontend", "backend", "fullstack", "ba_po_pm", "ui_ux", "game", "other",
    )  # fmt: skip  # #284 thêm bảy vai trò
    assert rules.config_version != "2026-11-06.1"


def test_ad10_ghi_chu_pham_vi_ba_ghi_chu_fr36_va_ghi_chu_so_nguon() -> None:
    notes = {n.code: n.text for n in load_rules().coverage_notes}
    assert list(notes) == ["n_sources", "posting_not_demand", "big_city_bias", "salary_disclosed_only"]
    assert notes["n_sources"] == "Dữ liệu chỉ gồm tin tuyển dụng IT đăng online trên {n} nguồn."
    assert notes["posting_not_demand"] == "Tin tuyển dụng không đồng nghĩa với vị trí đang thực sự cần người."
    assert notes["big_city_bias"] == "Dữ liệu nghiêng về thành phố lớn và công ty lớn."
    assert notes["salary_disclosed_only"] == "Con số lương chỉ phản ánh những tin có công bố lương."


def test_ad10_bang_nhan_sang_ma_snake_case_dung_theo_issue() -> None:
    rules = load_rules()
    # #285: 34 tỉnh, thành sau 1/7/2025, Remote, Nước ngoài, không xác định; không còn "Khác".
    codes = list(rules.city_codes.values())
    assert codes[:4] == ["ha_noi", "ho_chi_minh", "da_nang", "hai_phong"]
    assert codes[-3:] == ["remote", "abroad", "unknown"]
    assert len(codes) == 37 and "other" not in codes
    assert rules.city_codes["TP.HCM"] == "ho_chi_minh" and rules.city_codes["Nước ngoài"] == "abroad"
    assert rules.role_codes == {
        "Embedded": "embedded", "AI/ML Engineer": "ai_ml", "Data Engineer": "data_engineer",
        "Data Analyst/BI": "data_analyst", "QA/Tester": "qa", "DevOps": "devops", "Mobile": "mobile",
        "Frontend": "frontend", "Backend": "backend", "Other": "other",
        # #284: nhãn mới của bộ phân loại (#283)
        "Data Scientist": "data_scientist", "Security": "security", "Hạ tầng/IT support": "it_infra",
        "Fullstack": "fullstack", "BA/PO/PM": "ba_po_pm", "UI/UX": "ui_ux", "Game": "game",
    }  # fmt: skip
    assert rules.level_codes == {
        "Intern": "intern", "Fresher": "fresher", "Junior": "junior", "Mid": "mid", "Senior": "senior",
        "Lead": "lead", "không xác định": "unknown",
    }  # fmt: skip
    assert set(rules.roles) == set(rules.role_codes.values())


def test_ad10_bang_nhan_khop_voi_luat_cua_bo_phan_loai() -> None:
    from haido_core.domain.classify import (
        ABROAD_CITY,
        NON_IT,
        OTHER_ROLE,
        REMOTE_CITY,
        UNKNOWN,
        default_classify_config,
    )

    rules, cfg = load_rules(), default_classify_config()
    assert set(rules.city_codes) == {r.label for r in cfg.city_rules} | {REMOTE_CITY, ABROAD_CITY, UNKNOWN}  # #285
    # #283: nhãn mới của bộ phân loại báo cáo như nhãn cũ qua report_as cho tới #284.
    assert set(rules.role_codes) == {cfg.report_as.get(r.label, r.label) for r in cfg.role_rules} | {OTHER_ROLE}
    assert NON_IT not in rules.role_codes
    assert set(rules.level_codes) == {r.label for r in cfg.seniority_rules} | {UNKNOWN}


# ---------------------------------------------------------------- #263: nguồn không bao giờ được đếm


def test_ad10_nguon_bi_loai_nam_trong_config_va_gom_linkedin() -> None:
    rules = load_rules()
    assert rules.excluded_sources == ("linkedin",)
    assert not set(rules.excluded_sources) & set(rules.auto_sources)


def test_ad10_nguon_bi_loai_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    assert load_rules(_base(tmp_path)).excluded_sources == ("x",)
    empty = _write(tmp_path, BASE.replace('excluded = ["x"]', "excluded = []"))
    assert load_rules(empty).excluded_sources == ()


def test_ad10_nguon_bi_loai_duoc_chuan_hoa_cat_khoang_trang_va_ha_chu_thuong(tmp_path: Path) -> None:
    rules = load_rules(_write(tmp_path, BASE.replace('excluded = ["x"]', 'excluded = ["LinkedIn ", " Foo"]')))
    assert rules.excluded_sources == ("linkedin", "foo")


def test_ad10_thieu_sources_excluded_thi_bao_loi_tieng_viet(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="thiếu") as exc:
        load_rules(_write(tmp_path, BASE.replace('excluded = ["x"]\n', "")))
    assert "sources.excluded" in str(exc.value)


@pytest.mark.parametrize("value", ['"linkedin"', "[1]", '[""]', '["  "]', '["x", "x"]', '["x", " X"]', '["a"]', '[" A "]'])
def test_ad10_sources_excluded_sai_thi_bao_loi(tmp_path: Path, value: str) -> None:
    with pytest.raises(ConfigError, match="sources.excluded"):
        load_rules(_write(tmp_path, BASE.replace('excluded = ["x"]', f"excluded = {value}")))


def test_ad10_config_version_da_tang_khi_them_nguon_bi_loai() -> None:
    assert load_rules().config_version not in {"2026-11-06.1", "2026-11-09.1"}


def test_ad10_thu_hang_nguon_cho_dai_dien_cum() -> None:
    rules = load_rules()
    assert rules.source_priority[0] == "itviec"
    assert "topcv" in rules.source_priority
    assert set(rules.auto_sources) <= set(rules.source_priority)


def test_ad10_config_version_da_tang_khi_them_gioi_han_cv() -> None:
    assert load_rules().config_version not in {"2026-11-06.1", "2026-11-09.1", "2026-11-10.1", "2026-11-10.2"}


def test_ad10_gioi_han_cv_mac_dinh_la_5_mib_pdf_va_docx() -> None:
    rules = load_rules()
    assert rules.cv_max_bytes == 5 * 1024 * 1024
    assert rules.cv_types == (PDF, DOCX)


def test_ad10_gioi_han_cv_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    rules = load_rules(_base(tmp_path, cv_max_bytes="1024", cv_types='["application/pdf"]'))
    assert (rules.cv_max_bytes, rules.cv_types) == (1024, (PDF,))


def test_ad10_cv_khong_doi_nguong_mau_theta_va_ghi_chu_pham_vi() -> None:
    rules = load_rules()
    assert (rules.min_sample, rules.theta_core, rules.theta_common) == (30, 0.3, 0.1)
    assert [n.code for n in rules.coverage_notes] == [
        "n_sources",
        "posting_not_demand",
        "big_city_bias",
        "salary_disclosed_only",
    ]


@pytest.mark.parametrize("khoa", ["cv_max_bytes", "cv_types"])
def test_ad10_thieu_khoa_cv_thi_bao_loi_tieng_viet(tmp_path: Path, khoa: str) -> None:
    with pytest.raises(ConfigError, match="thiếu") as exc:
        load_rules(_base(tmp_path, drop=khoa))
    assert khoa in str(exc.value)


@pytest.mark.parametrize(
    ("swap", "khoa"),
    [
        ({"cv_max_bytes": "0"}, "cv_max_bytes"),
        ({"cv_max_bytes": "-5"}, "cv_max_bytes"),
        ({"cv_max_bytes": "5.5"}, "cv_max_bytes"),
        ({"cv_max_bytes": '"5MB"'}, "cv_max_bytes"),
        ({"cv_max_bytes": "true"}, "cv_max_bytes"),
        ({"cv_types": "[]"}, "cv_types"),
        ({"cv_types": '"application/pdf"'}, "cv_types"),
        ({"cv_types": '["application/pdf", "application/pdf"]'}, "cv_types"),
        ({"cv_types": '["pdf"]'}, "cv_types"),
        ({"cv_types": '["application/pdf", 3]'}, "cv_types"),
        ({"cv_types": '["Application/PDF"]'}, "cv_types"),
        ({"cv_types": '["image/png"]'}, "cv_types"),
        ({"cv_types": '["application/pdf", "application/zip"]'}, "cv_types"),
        ({"cv_max_bytes": "52428801"}, "cv_max_bytes"),
    ],
)
def test_ad10_gioi_han_cv_sai_thi_bao_loi_tieng_viet(tmp_path: Path, swap: dict[str, str], khoa: str) -> None:
    with pytest.raises(ConfigError, match=khoa):
        load_rules(_base(tmp_path, **swap))


def test_ad10_cv_max_bytes_dung_50_mib_van_duoc(tmp_path: Path) -> None:
    rules = load_rules(_base(tmp_path, cv_max_bytes=str(50 * 1024 * 1024)))
    assert rules.cv_max_bytes == 50 * 1024 * 1024


# ---------------------------------------------------------------- #163, #134: cấp bậc lọc được của bản đồ


def test_fr33_cap_bac_loc_duoc_nam_trong_config_theo_dung_danh_sach_cua_134() -> None:
    rules = load_rules()
    assert rules.level_options == ("entry", "intern", "fresher", "junior", "mid", "senior", "lead", "unknown")
    assert rules.level_groups == {"entry": ("intern", "fresher", "junior")}
    assert "unknown" not in rules.level_groups["entry"]
    assert set(rules.level_options) - set(rules.level_groups) == set(rules.level_codes.values())


def test_fr33_config_version_da_tang_khi_them_cap_bac_loc_duoc() -> None:
    old = {"2026-11-06.1", "2026-11-09.1", "2026-11-10.1", "2026-11-10.2", "2026-11-10.3"}
    assert load_rules().config_version not in old


def test_fr33_cap_bac_khong_doi_nguong_mau_theta_va_ghi_chu_pham_vi() -> None:
    rules = load_rules()
    assert (rules.min_sample, rules.theta_core, rules.theta_common) == (30, 0.3, 0.1)
    assert [n.code for n in rules.coverage_notes] == [
        "n_sources",
        "posting_not_demand",
        "big_city_bias",
        "salary_disclosed_only",
    ]


def test_fr33_cap_bac_loc_duoc_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    rules = load_rules(_base(tmp_path))
    assert rules.level_options == ("entry", "junior", "unknown")
    assert rules.level_groups == {"entry": ("junior",)}


@pytest.mark.parametrize("khoa", ["level_options", "level_groups"])
def test_fr33_thieu_khoa_cap_bac_thi_bao_loi_tieng_viet(tmp_path: Path, khoa: str) -> None:
    body = BASE.replace(LEVEL_OPTIONS, "") if khoa == "level_options" else BASE.replace(LEVEL_GROUPS, "")
    with pytest.raises(ConfigError, match="thiếu") as exc:
        load_rules(_write(tmp_path, body))
    assert khoa in str(exc.value)


@pytest.mark.parametrize(
    ("options", "groups"),
    [
        ('["entry", "junior", "unknown", "all"]', 'entry = ["junior"]'),
        ('["entry", "junior", "unknown", "entry"]', 'entry = ["junior"]'),
        ('["entry", "junior"]', 'entry = ["junior"]'),
        ('["junior", "unknown"]', 'entry = ["junior"]'),
        ('["entry", "junior", "unknown", "principal"]', 'entry = ["junior"]'),
        ('["entry", "junior", "unknown"]', 'entry = ["principal"]'),
        ('["entry", "junior", "unknown"]', 'entry = ["junior", "unknown"]'),
        ('["entry", "junior", "unknown"]', "entry = []"),
        ('["entry", "junior", "unknown"]', 'junior = ["unknown"]'),
        ('["entry", "junior", "unknown"]', 'all = ["junior"]'),
        ('["entry", "junior", "unknown"]', 'entry = ["junior", "junior"]'),
        ("[]", 'entry = ["junior"]'),
        ('"entry"', 'entry = ["junior"]'),
        ('["entry", 3, "junior", "unknown"]', 'entry = ["junior"]'),
    ],
    ids=[
        "options_co_all",
        "options_trung",
        "options_thieu_unknown",
        "options_thieu_nhom",
        "options_ma_la",
        "nhom_thanh_vien_la",
        "nhom_chua_unknown",
        "nhom_rong",
        "ten_nhom_trung_ma_cap",
        "ten_nhom_la_all",
        "thanh_vien_trung",
        "options_rong",
        "options_sai_kieu",
        "options_phan_tu_sai_kieu",
    ],
)
def test_fr33_cap_bac_loc_duoc_sai_thi_bao_loi_tieng_viet(tmp_path: Path, options: str, groups: str) -> None:
    body = BASE.replace(LEVEL_OPTIONS, f"level_options = {options}\n").replace(
        LEVEL_GROUPS, f"[level_groups]\n{groups}\n"
    )
    with pytest.raises(ConfigError, match="level_"):
        load_rules(_write(tmp_path, body))


def test_fr33_level_groups_khong_phai_bang_thi_bao_loi_tieng_viet_khong_crash(tmp_path: Path) -> None:
    body = 'level_groups = 3\n' + BASE.replace(LEVEL_GROUPS, "")
    with pytest.raises(ConfigError, match="level_groups phải là bảng"):
        load_rules(_write(tmp_path, body))


def test_fr33_ten_nhom_sai_dang_thi_bao_loi_tieng_viet(tmp_path: Path) -> None:
    body = BASE.replace(LEVEL_OPTIONS, 'level_options = ["En-try", "junior", "unknown"]\n').replace(
        LEVEL_GROUPS, '[level_groups]\n"En-try" = ["junior"]\n'
    )
    with pytest.raises(ConfigError, match="level_groups.*tên nhóm"):
        load_rules(_write(tmp_path, body))


def test_fr33_ma_trong_level_options_sai_dang_thi_bao_loi_tieng_viet(tmp_path: Path) -> None:
    body = (
        BASE.replace(LEVEL, '[labels.level]\n"Junior" = "Jun-ior"\n"không xác định" = "unknown"\n')
        .replace(LEVEL_OPTIONS, 'level_options = ["entry", "Jun-ior", "unknown"]\n')
        .replace(LEVEL_GROUPS, '[level_groups]\nentry = ["Jun-ior"]\n')
    )
    with pytest.raises(ConfigError, match="level_options.*a-z0-9_"):
        load_rules(_write(tmp_path, body))


def test_fr33_hai_nhom_khong_chung_thanh_vien(tmp_path: Path) -> None:
    level = '[labels.level]\n"Intern" = "intern"\n"Junior" = "junior"\n"không xác định" = "unknown"\n'
    body = (
        BASE.replace(LEVEL, level)
        .replace(LEVEL_OPTIONS, 'level_options = ["entry", "early", "intern", "junior", "unknown"]\n')
        .replace(LEVEL_GROUPS, '[level_groups]\nentry = ["intern", "junior"]\nearly = ["junior"]\n')
    )
    with pytest.raises(ConfigError, match="level_groups"):
        load_rules(_write(tmp_path, body))


# ----------------------------------------------------------------------------- #280: số năm kinh nghiệm


def test_fr33_moc_so_nam_nam_trong_config_theo_dung_issue_280() -> None:
    assert load_rules().years_options == (0, 1, 2, 3, 5)


def test_fr33_config_version_da_tang_khi_them_moc_so_nam() -> None:
    old = {"2026-11-06.1", "2026-11-09.1", "2026-11-10.1", "2026-11-10.2", "2026-11-10.3", "2026-11-11.1"}
    assert load_rules().config_version not in old


def test_fr33_moc_so_nam_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    assert load_rules(_write(tmp_path, BASE)).years_options == (0, 1, 3)


def test_fr33_thieu_years_options_thi_bao_loi_tieng_viet(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="years_options"):
        load_rules(_write(tmp_path, BASE.replace(YEARS_OPTIONS, "")))


@pytest.mark.parametrize("value", ["[]", "[-1, 2]", "[1, 1]", "[2, 1]", "[1.5]", '["1"]', "[true]", "3"])
def test_fr33_years_options_sai_thi_bao_loi_tieng_viet(tmp_path: Path, value: str) -> None:
    body = BASE.replace(YEARS_OPTIONS, f"years_options = {value}\n")
    with pytest.raises(ConfigError, match="years_options"):
        load_rules(_write(tmp_path, body))


# ---------------------------------------------------------------- #230: trọng số mức khớp của tin dán (FR-28, AD-10)


def test_fr28_rules_that_co_trong_so_3_2_1_va_phien_ban_moi() -> None:
    rules = load_rules()
    assert rules.posting_match_weights == {"core": 3, "common": 2, "specific": 1}
    assert rules.config_version == "2026-12-09.1"  # #191: thêm [salary] (#176: 2026-12-07.1)  # #176: đổi cùng classify_version (#164: 2026-12-01.1)  # đổi giá trị trong rules.toml thì tăng phiên bản


def test_fr28_trong_so_tu_file_cau_hinh(tmp_path: Path) -> None:
    body = BASE.replace("weight_core = 3", "weight_core = 5")
    assert load_rules(_write(tmp_path, body)).posting_match_weights == {"core": 5, "common": 2, "specific": 1}


@pytest.mark.parametrize(
    "body",
    [
        BASE.replace(POSTING, ""),  # thiếu cả bảng
        BASE.replace("weight_common = 2\n", ""),  # thiếu một khóa
        BASE.replace("weight_core = 3", "weight_core = 0"),  # không dương
        BASE.replace("weight_core = 3", "weight_core = 2.5"),  # không nguyên
        BASE.replace("weight_core = 3", "weight_core = true"),  # bool không phải số
        BASE.replace("weight_core = 3", "weight_core = 1"),  # core nhỏ hơn common
        BASE.replace("weight_specific = 1", "weight_specific = 2\nweight_extra = 1"),  # khóa lạ
    ],
    ids=["thieu_bang", "thieu_khoa", "khong_duong", "khong_nguyen", "bool", "sai_thu_tu", "khoa_la"],
)
def test_fr28_trong_so_sai_la_loi_cau_hinh(tmp_path: Path, body: str) -> None:
    with pytest.raises(ConfigError, match="posting_match"):
        load_rules(_write(tmp_path, body))


def test_fr26_rules_that_co_tran_cua_post_posting_reads() -> None:
    rules = load_rules()
    assert rules.posting_max_chars == 20_000  # FR-26
    # Tệ nhất 4 byte UTF-8 mỗi ký tự cộng phần phụ trội của JSON (dấu nháy, escape xuống dòng): 131072 byte phủ được.
    assert rules.posting_max_body_bytes == 131_072 >= 4 * rules.posting_max_chars + 1024


def test_fr26_tran_post_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    body = BASE.replace("max_chars = 20000", "max_chars = 5000").replace("max_body_bytes = 131072", "max_body_bytes = 40000")
    rules = load_rules(_write(tmp_path, body))
    assert (rules.posting_max_chars, rules.posting_max_body_bytes) == (5000, 40000)


@pytest.mark.parametrize(
    "body",
    [
        BASE.replace(POSTING_READ, ""),  # thiếu cả bảng
        BASE.replace("max_chars = 20000\n", ""),  # thiếu khóa
        BASE.replace("max_body_bytes = 131072\n", ""),
        BASE.replace("max_chars = 20000", "max_chars = 0"),
        BASE.replace("max_chars = 20000", "max_chars = 2.5"),
        BASE.replace("max_chars = 20000", "max_chars = true"),
        BASE.replace("max_body_bytes = 131072", "max_body_bytes = 19999"),  # nhỏ hơn số ký tự: một ký tự ít nhất một byte
        BASE.replace("max_body_bytes = 131072", "max_body_bytes = 99999999"),  # vượt trần tuyệt đối 1 MiB
        BASE.replace("max_body_bytes = 131072", "max_body_bytes = 131072\nextra = 1"),  # khóa lạ
    ],
    ids=["thieu_bang", "thieu_chars", "thieu_bytes", "chars_0", "chars_float", "chars_bool", "bytes_nho", "bytes_vuot_tran", "khoa_la"],
)
def test_fr26_tran_post_sai_la_loi_cau_hinh(tmp_path: Path, body: str) -> None:
    with pytest.raises(ConfigError, match="posting_read"):
        load_rules(_write(tmp_path, body))


def test_fr30_rules_that_co_nguong_khoang_tin_cay() -> None:
    assert load_rules().posting_ci_below_n == 100


@pytest.mark.parametrize(
    "body",
    [
        BASE.replace(POSTING_MARKET, ""),
        BASE.replace("ci_below_n = 100", "ci_below_n = 30"),  # phải lớn hơn min_sample
        BASE.replace("ci_below_n = 100", "ci_below_n = 100.5"),
        BASE.replace("ci_below_n = 100", "ci_below_n = true"),
        BASE.replace("ci_below_n = 100", "ci_below_n = 100\nextra = 1"),
    ],
    ids=["thieu_bang", "bang_min_sample", "float", "bool", "khoa_la"],
)
def test_fr30_nguong_khoang_tin_cay_sai_la_loi_cau_hinh(tmp_path: Path, body: str) -> None:
    with pytest.raises(ConfigError, match="posting_market"):
        load_rules(_write(tmp_path, body))




# ---------------------------------------------------------------- #191: lương đăng tuyển (DEC-10 #136, AD-10)


def test_ad10_gh191_rules_that_co_luat_luong_dang_tuyen() -> None:
    rules = load_rules()
    salary = rules.salary
    assert (salary.version, salary.upto_factor, salary.min_vnd_month, salary.max_vnd_month) == (
        "salary-1", 0.9, 1_000_000, 500_000_000
    )
    assert rules.min_sample == 30  # ngưỡng 30 của DEC-10 dùng lại min_sample của chính sách hiển thị, không khóa riêng


def test_ad10_gh191_luat_luong_doc_tu_file_chi_dinh(tmp_path: Path) -> None:
    body = BASE.replace("upto_factor = 0.9", "upto_factor = 0.8").replace('"salary-1"', '"salary-x"')
    salary = load_rules(_write(tmp_path, body)).salary
    assert (salary.version, salary.upto_factor) == ("salary-x", 0.8)


@pytest.mark.parametrize(
    "body",
    [
        BASE.replace(SALARY, ""),
        BASE.replace('parser_version = "salary-1"\n', ""),
        BASE.replace('"salary-1"', '""'),
        BASE.replace('"salary-1"', "1"),
        BASE.replace("upto_factor = 0.9", "upto_factor = 0"),
        BASE.replace("upto_factor = 0.9", "upto_factor = 1.5"),
        BASE.replace("upto_factor = 0.9", "upto_factor = true"),
        BASE.replace("upto_factor = 0.9", 'upto_factor = "0.9"'),
        BASE.replace("min_vnd_month = 1000000", "min_vnd_month = 0"),
        BASE.replace("min_vnd_month = 1000000", "min_vnd_month = 600000000"),  # lớn hơn max
        BASE.replace("max_vnd_month = 500000000", "max_vnd_month = 1.5e8"),
        BASE.replace("max_vnd_month = 500000000", "max_vnd_month = 3000000000"),  # vượt cột INTEGER
        BASE.replace("max_vnd_month = 500000000", "max_vnd_month = 500000000\nextra = 1"),
    ],
    ids=["thieu_bang", "thieu_phien_ban", "phien_ban_rong", "phien_ban_so", "he_so_0", "he_so_tren_1", "he_so_bool", "he_so_chuoi",
         "can_duoi_0", "can_duoi_tren_can_tren", "can_tren_float", "can_tren_vuot_integer", "khoa_la"],
)
def test_ad10_gh191_luat_luong_sai_la_loi_cau_hinh(tmp_path: Path, body: str) -> None:
    with pytest.raises(ConfigError, match="salary"):
        load_rules(_write(tmp_path, body))
