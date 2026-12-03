"""#164 — kiểu làm việc của tin: trường có cấu trúc của nguồn thắng chữ; chữ đọc bằng cụm có phiên bản; không tín hiệu là unstated."""

import pytest

from haido_core.config import load_classify_config
from haido_core.domain.classify import RuleClassifier
from haido_core.domain.posting_text import fold
from haido_core.domain.registry import PostingFacts

CFG = load_classify_config()
CLF = RuleClassifier(CFG)


def wm(jd: str = "", *, title: str = "Backend Developer", location: str | None = "Hà Nội", structured: str | None = None) -> str:
    facts = PostingFacts(title, "topcv", None, None, location, full_text=fold(jd), source_work_model=structured)
    return CLF.classify(facts).work_model


@pytest.mark.parametrize(
    ("value", "expected"),
    [("At office", "onsite"), ("Hybrid", "hybrid"), ("Remote", "remote"), ("On-site", "onsite"), ("Onsite", "onsite"),
     ("Remote - Vietnam", "remote"), ("Work from office", "onsite")],
)
def test_gh164_truong_co_cau_truc_cua_itviec_anh_xa_dong(value: str, expected: str) -> None:
    assert wm(structured=value) == expected


def test_gh164_truong_co_cau_truc_thang_chu_trong_jd() -> None:
    assert wm("Fully remote, làm việc từ xa toàn thời gian", structured="At office") == "onsite"
    assert wm("Làm việc tại văn phòng, onsite", structured="Remote") == "remote"


def test_gh164_gia_tri_co_cau_truc_la_thi_doc_chu() -> None:
    assert wm("Hybrid working model", structured="Flexible??") == "hybrid"
    assert wm("không nói gì", structured="") == "unstated"


@pytest.mark.parametrize(
    "jd",
    ["Hình thức: Hybrid", "Hybrid work", "Hybrid working model", "Hybrid mode", "Hybrid policy", "Hybrid schedule",
     "Làm việc hybrid", "Chế độ hybrid", "Hình thức làm việc: Hybrid", "Work model: Hybrid", "Remote + office",
     "Làm việc kết hợp tại văn phòng", "Kết hợp onsite và online", "Linh hoạt onsite/remote", "2 days in office per week"],
)
def test_gh164_cum_hybrid_co_ngu_canh(jd: str) -> None:
    assert wm(jd) == "hybrid"


@pytest.mark.parametrize(
    "jd",
    ["Hybrid lakehouse", "Hybrid role", "Hybrid data analyst", "Hybrid data engineer", "Nền tảng dữ liệu (hybrid)",
     "Hybrid framework", "Hybrid development", "Hybrid solution", "Hybrid (Flutter, React Native)", "Hybrid app",
     "Hybrid cloud", "Hybrid mobile developer"],
)
def test_gh164_hybrid_tran_khong_du(jd: str) -> None:
    assert wm(jd) == "unstated"


@pytest.mark.parametrize(
    "jd",
    ["Fully remote", "100% remote", "Remote work", "Remote working", "Remote job", "Remote position", "Remote role",
     "Remote-first", "Làm việc từ xa", "Làm việc remote", "Hình thức: Remote", "Work from home", "WFH toàn thời gian"],
)
def test_gh164_cum_remote_co_ngu_canh(jd: str) -> None:
    assert wm(jd) == "remote"


@pytest.mark.parametrize(
    "jd",
    ["Remote Inc. tuyển dụng", "Công ty Remote Technologies", "Làm việc ở các remote locations", "Remote team",
     "We are a fully remote team", "Remote control", "Remote access", "Remote debug", "Remote debugging",
     "Kinh nghiệm remote desktop, remote server", "Remote sensing", "Git remote repository", "Remotely hosted",
     "Premoted"],
)
def test_gh164_remote_khong_co_ngu_canh_lam_viec(jd: str) -> None:
    assert wm(jd) == "unstated"


@pytest.mark.parametrize(
    "jd",
    ["Work onsite", "Working on-site", "Work at office", "Working in office", "Full-time, on-site",
     "Làm việc tại văn phòng", "Làm việc onsite", "Hình thức: Onsite", "Hình thức: Tại văn phòng", "100% onsite",
     "Office-based", "5 days onsite", "5 ngày/tuần tại văn phòng"],
)
def test_gh164_cum_onsite_co_ngu_canh(jd: str) -> None:
    assert wm(jd) == "onsite"


@pytest.mark.parametrize(
    "jd",
    ["On-site deployment", "On-site installation", "On-site support", "Onsite business trip", "Work onsite in Japan",
     "Kinh nghiệm làm việc tại công ty phần mềm", "Flexible in office hours", "Onsite tại Hà Nội", "On-site", "onsites",
     "Work in office hours"],
)
def test_gh164_onsite_khong_co_ngu_canh(jd: str) -> None:
    assert wm(jd) == "unstated"


@pytest.mark.parametrize(
    "jd",
    ["2 days WFH", "WFH 2 ngày/tuần", "Work from home 2 days a week", "Onsite 3 ngày/tuần", "3 ngày onsite, 2 ngày WFH",
     "4 days in office", "1 ngày làm việc tại văn phòng", "Làm việc 2 ngày remote mỗi tuần", "Remote 2 days a week"],
)
def test_gh164_n_ngay_hai_chieu_la_hybrid(jd: str) -> None:
    assert wm(jd) == "hybrid"


def test_gh164_n_ngay_bien_tu_va_5_ngay() -> None:
    assert wm("3 days officer") == "unstated"
    assert wm("5 days WFH") == "remote"
    assert wm("5 days onsite") == "onsite"
    assert wm("15 days onsite") == "unstated"


def test_gh164_cum_xuyen_mot_dong_xuong_hang() -> None:
    assert wm("Hình thức:\nRemote") == "remote"
    assert wm("Làm việc\ntừ xa") == "remote"
    assert wm("Hybrid\nwork model") == "hybrid"


def test_gh164_vua_remote_vua_onsite_ngu_canh_la_hybrid() -> None:
    assert wm("Làm việc tại văn phòng hoặc làm việc từ xa") == "hybrid"
    assert wm("Work onsite. Fully remote option") == "hybrid"
    assert wm("On-site", location="Remote") == "unstated"  # chữ trơn không phải ngữ cảnh làm việc


def test_gh164_cum_o_chuc_danh_va_dia_diem_cung_duoc_doc() -> None:
    assert wm(title="Backend Developer (Fully Remote)") == "remote"
    assert wm(location="Hà Nội - hybrid working") == "hybrid"


def test_gh164_khong_tin_hieu_la_unstated_khong_phai_onsite() -> None:
    assert wm("Yêu cầu: Python, Django. Lương thỏa thuận.") == "unstated"
    assert wm("") == "unstated"
    assert wm(location=None) == "unstated"


def test_gh164_hedge_la_cum_nhieu_chu_trong_cung_cau() -> None:
    assert wm("Quyền lợi\nHỗ trợ làm việc từ xa khi cần") == "unstated"
    assert wm("Làm việc tại văn phòng.\nHỗ trợ làm việc từ xa khi cần.") == "onsite"
    assert wm("Thỉnh thoảng được WFH") == "unstated"
    assert wm("Remote work as needed") == "unstated"
    assert wm("Làm việc từ xa khi có nhu cầu") == "unstated"
    assert wm("Remote work occasionally") == "unstated"


def test_gh164_ho_tro_tran_khong_giet_remote() -> None:
    assert wm("Hình thức: Remote. Yêu cầu hỗ trợ khách hàng") == "remote"
    assert wm("Fully remote. Hỗ trợ team QA khi cần.") == "remote"


def test_gh164_dong_ho_tro_chi_chan_remote_khong_chan_hybrid() -> None:
    assert wm("Hybrid work; hỗ trợ làm việc từ xa khi cần") == "hybrid"


def test_gh164_dong_dai_khong_loi_va_cum_la_theo_bien_chu() -> None:
    assert wm("x" * 60000) == "unstated"
    assert wm("Hybrid workaround") == "unstated"

# ---- Đợt rà lại 2026-12-01: hiệu năng và che cụm

def _timed(jd: str) -> float:
    import time

    facts = PostingFacts("Backend Developer", "topcv", None, None, "Hà Nội", full_text=jd)  # không fold: giữ nguyên dãy khoảng trắng
    t0 = time.perf_counter()
    CLF.classify(facts)
    return time.perf_counter() - t0


@pytest.mark.parametrize("filler", [" ", "\n", " \n"])
@pytest.mark.parametrize("kw", ["che do", "hinh thuc", "hinh thuc lam viec", "work model", "lam viec"])
def test_gh164_redos_khoang_trang_dai_khong_cham(kw: str, filler: str) -> None:
    assert _timed(kw + filler * 24_500 + "x") < 0.5


def test_gh164_tim_cau_tuyen_tinh_khi_nhieu_dong() -> None:
    assert _timed(fold("wfh hỗ trợ khi cần\n" * 1800)) < 0.5


@pytest.mark.parametrize("jd", ["office/remote\ncontrol", "office/remote  control", "office/hybrid\ncloud", "office/remote \n control"])
def test_gh164_che_cum_khoang_trang_bat_ky(jd: str) -> None:
    assert wm(jd) == "unstated"


@pytest.mark.parametrize("jd", ["office/remote  control", "office/remote\n\n control", "office/hybrid   cloud"])
def test_gh164_che_cum_khong_fold_nhieu_khoang_trang(jd: str) -> None:
    facts = PostingFacts("Backend Developer", "topcv", None, None, "Hà Nội", full_text=jd)  # không fold
    assert CLF.classify(facts).work_model == "unstated"


def test_gh164_dau_ba_cham_ket_thuc_cau() -> None:
    assert wm("Fully remote… Hỗ trợ khi cần") == "remote"
