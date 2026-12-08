"""FR-26, FR-28, FR-29, AD-9, AD-11, AD-22 — mỗi tiêu chí chấp nhận của story #124 (Soi tin) có test phủ nó (#239).

Bảng `COVERAGE` ghi, cho từng AC của #124, các test đã có (đường dẫn, tên hàm hoặc tên `it(...)` của vitest). Test ở đây kiểm rằng
mọi test được nêu còn tồn tại (web: khớp đúng tiêu đề của một `it("...")` hoặc `test("...")`, không khớp đoạn chữ bất kỳ trong file) (đổi tên hay xóa một test mà không sửa bảng thì đỏ), mỗi AC có ít nhất một test phía máy chủ mang mã
FR hoặc AD trong tên, và mỗi AC về màn hình có ít nhất một test phía web. Bảng không chạy lại các test đó: `pytest tests/api` và
`vitest` chạy chúng.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CODE_IN_NAME = re.compile(r"^test_(fr|ad)\d+_")

API_READ = "tests/api/test_fr26_posting_read.py"
API_CAPS = "tests/api/test_gh230_posting_read_caps.py"
API_CHECK = "tests/api/test_fr28_posting_check.py"
API_STAT = "tests/api/test_gh234_soi_tin_stat.py"
API_MODEL = "tests/api/test_gh232_model_reader.py"
API_AD11 = "tests/api/test_ad11_posting_read.py"
WEB_SCREEN = "web/tests/gh233-gh236-gh237-soi-tin-screen.test.tsx"
WEB_VIEW = "web/tests/gh237-soi-tin-view.test.ts"
WEB_RESULT = "web/tests/gh387-gh388-gh389-soi-tin-result.test.tsx"

PENDING_PROD: dict[int, str] = {
    1: '"within 15 seconds" chưa được đo: chờ lần đo trên prod của #238 (specs/232-doc-tin-mo-hinh/tdd.md, mục "Đo trên prod"). '
    "Test máy chủ chỉ giữ trần 12 giây của cổng và hạn tổng, không phải số đo thật."
}
"""AC của #124 mà một phần của nó chưa có test và chờ đo thật. Không được coi là đã phủ."""


@dataclass(frozen=True)
class Ac:
    number: int
    text: str
    codes: tuple[str, ...]
    api: tuple[tuple[str, str], ...]
    """(file, tên hàm test) phía máy chủ."""
    web: tuple[tuple[str, str], ...]
    """(file, đoạn tên của `it(...)`) phía web; rỗng khi AC chỉ thuộc máy chủ."""


COVERAGE: tuple[Ac, ...] = (
    Ac(
        1,
        '"Soi tin" shows the recognised role and level within 15 seconds. Changing either recalculates the result without pasting again.',
        ("FR-26", "FR-27", "AD-9", "AD-22"),
        (
            (API_READ, "test_fr26_tin_backend_junior_co_du_su_kien_dong"),
            (API_READ, "test_fr27_tin_devops_co_nhanh_va_tin_thu_thap_khop"),
            (API_MODEL, "test_fr26_ket_qua_hop_le_qua_schema_la_du_lieu_dung_hinh"),
            (API_MODEL, "test_gh238_cong_dat_timeout_http_khong_qua_12_giay_va_ket_noi_ngan"),
            (API_MODEL, "test_gh238_het_gio_la_504_read_timeout"),
            (API_MODEL, "test_gh238_may_chu_nho_giot_van_bi_cat_o_han_tong_504"),
            (API_CHECK, "test_fr28_doi_vai_tro_hay_cap_khong_can_dan_lai"),
        ),
        (
            (WEB_SCREEN, "AC1: vai trò và cấp đọc từ tin hiện ở đầu kết quả, kèm nhãn quay về ô nếu có"),
            (WEB_SCREEN, "AC2: đổi cấp gọi đúng một lần posting-check nữa, không đọc lại tin"),
        ),
    ),
    Ac(
        2,
        'With saved skills, each skill in the posting is marked "I have" or "I lack", grouped as core, common, or specific to this company.',
        ("FR-28", "FR-29", "AD-22"),
        (
            (API_CHECK, "test_fr28_tung_ky_nang_co_co_have"),
            (API_CHECK, "test_fr29_nhom_cua_tung_ky_nang_va_thu_tu_do_may_chu"),
            (API_CHECK, "test_fr28_vi_du_16_tren_18_la_89_phan_tram"),
            (API_STAT, "test_gh234_ac1_ky_nang_da_luu_ma_tin_nhac_la_have_true_con_lai_false"),
            (API_STAT, "test_gh234_ac2_nhom_core_common_specific_theo_theta_cua_snapshot"),
        ),
        ((WEB_SCREEN, "FR-14 AC2 có hồ sơ: mức khớp, đếm theo nhóm, Có/Thiếu, tỷ lệ, Nên đưa lên đầu CV, so với tin tương tự, chân trang"), (WEB_VIEW, "có hồ sơ: mức khớp, đếm theo nhóm có/tổng, từng kỹ năng Có hoặc Thiếu kèm tỷ lệ")),
    ),
    Ac(
        3,
        "The skills the person has that the posting names are listed, ready to put first in a CV.",
        ("FR-28",),
        (
            (API_CHECK, "test_fr28_cv_first_la_ky_nang_vua_co_vua_duoc_tin_nhac"),
            (API_STAT, "test_gh235_ac1_cv_first_la_dung_ky_nang_da_luu_va_tin_nhac_theo_thu_tu_skills"),
        ),
        ((WEB_VIEW, "gh235 danh sách Nên đưa lên đầu CV: tên kỹ năng theo thứ tự cv_first của API, chỉ kỹ năng đã có"),),
    ),
    Ac(
        4,
        "With no saved skills, the person can tick skills or upload a CV first, or see only the market comparison (#125) and the warning check (#126).",
        ("FR-28", "AD-22"),
        (
            (API_CHECK, "test_fr28_khong_ho_so_chi_hien_nhom_va_ty_le"),
            (API_STAT, "test_gh234_ac1_khong_co_ho_so_thi_have_va_level_deu_null"),
        ),
        ((WEB_SCREEN, "FR-14 AC3 không hồ sơ: nhóm và tỷ lệ nhưng không mức khớp, không Có/Thiếu; ba lối đi; Chỉ xem so sánh mở mục so sánh"), ("web/tests/gh124-ac4-so-sanh-dau-hieu.test.tsx", "AC4 không hồ sơ: Chỉ xem so sánh mở so với thị trường và dấu hiệu cần kiểm thật"), (WEB_VIEW, "không hồ sơ: có nhóm và tỷ lệ, không mức khớp, không dấu Có/Thiếu, không đếm có/tổng")),
    ),
    Ac(
        5,
        "Text that is not a job posting, or that is too short, says so and matches nothing.",
        ("FR-26",),
        (
            (API_READ, "test_fr26_khong_phai_tin_khong_co_gi_de_khop"),
            (API_READ, "test_fr26_qua_ngan_khong_co_gi_de_khop"),
            (API_READ, "test_fr26_khong_thuoc_it_co_dau_tin_tuyen_dung_la_not_it"),
            (API_MODEL, "test_fr26_ngan_hon_200_ky_tu_la_too_short_khong_goi_model"),
            (API_MODEL, "test_fr26_model_noi_khong_phai_tin_thi_response_rong_va_co_ly_do"),
        ),
        ((WEB_VIEW, "mỗi lý do có một câu riêng và đều nói không tìm thấy tin"), (WEB_SCREEN, "tin bị từ chối cũng được nói qua vùng role=status")),
    ),
    Ac(
        6,
        "Text over the size limit is refused before it is read, and the limit is stated.",
        ("FR-26", "AD-9"),
        (
            (API_CAPS, "test_ad9_content_length_vuot_tran_bi_tu_choi_truoc_khi_phan_tich"),
            (API_CAPS, "test_ad9_text_20001_ky_tu_la_413_du_than_nho_hon_tran_byte"),
            (API_CAPS, "test_ad9_413_khai_trong_openapi_va_noi_ro_gioi_han"),
            ("tests/api/test_gh231_posting_rate_limit.py", "test_gh231_than_qua_lon_bi_413_truoc_va_khong_ton_luot"),
        ),
        ((WEB_SCREEN, "AC: vượt 20.000 ký tự thì khóa nút và nêu giới hạn, không gọi API"), (WEB_VIEW, "vượt trần thì over và có câu nêu giới hạn")),
    ),
    Ac(
        7,
        "The screen says the pasted text is not stored, and nothing says whether to apply.",
        ("AD-11", "FR-25"),
        (
            (API_AD11, "test_ad11_ma_nguon_va_route_khong_co_dau_vet_luu_tru"),
            (API_AD11, "test_ad11_post_khong_vao_cache_response"),
            (API_MODEL, "test_ad11_loi_cua_cong_khong_mang_chu_dan_o_thong_diep_log_hay_response"),
            (API_MODEL, "test_ad11_nguon_model_khong_giu_trang_thai_ve_chu_dan"),
        ),
        (
            (WEB_SCREEN, "AC1: có ô dán, bộ đếm, dòng không được lưu và nút Soi tin"),
            (WEB_SCREEN, "AC4: không có câu khuyên nộp hay không nộp trong bất kỳ chữ nào của màn"),
            # #389 (2026-12-08): khối tóm tắt đầu kết quả cũng không nói có nên nộp hay không.
            (WEB_RESULT, "AC4: câu không có chữ số ngoài ô dữ liệu, không nói có nên nộp hay không"),
        ),
    ),
)

def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def _web_defines(path: str, title: str) -> bool:
    """Có đúng một `it("<title>"` hoặc `test("<title>"` (nháy kép, đơn hay backtick) trong file vitest."""
    pattern = rf"\b(?:it|test)\(\s*([\"'`]){re.escape(title)}\1"
    return re.search(pattern, _read(path)) is not None


def _python_defines(path: str, name: str) -> bool:
    return re.search(rf"^(?:async )?def {re.escape(name)}\(", _read(path), re.MULTILINE) is not None


def test_ad9_story_124_co_bay_ac_va_bang_danh_so_du() -> None:
    assert [ac.number for ac in COVERAGE] == [1, 2, 3, 4, 5, 6, 7]
    assert all(ac.text and ac.codes and ac.api for ac in COVERAGE)


@pytest.mark.parametrize("ac", COVERAGE, ids=[f"AC{ac.number}" for ac in COVERAGE])
def test_fr26_moi_test_trong_bang_phu_ac_van_con_ton_tai(ac: Ac) -> None:
    missing = [(f, n) for f, n in ac.api if not _python_defines(f, n)]
    assert not missing, f"AC{ac.number}: test máy chủ không còn: {missing}"
    missing_web = [(f, n) for f, n in ac.web if not _web_defines(f, n)]
    assert not missing_web, f"AC{ac.number}: test web không còn: {missing_web}"


@pytest.mark.parametrize("ac", COVERAGE, ids=[f"AC{ac.number}" for ac in COVERAGE])
def test_fr26_moi_ac_co_it_nhat_mot_test_may_chu_mang_ma_fr_hoac_ad_trong_ten(ac: Ac) -> None:
    named = [n for _, n in ac.api if CODE_IN_NAME.match(n)]
    assert named, f"AC{ac.number} chưa có test tên bắt đầu bằng test_fr<số>_ hoặc test_ad<số>_ (#239 AC2)"


@pytest.mark.parametrize("ac", COVERAGE, ids=[f"AC{ac.number}" for ac in COVERAGE])
def test_fr26_moi_ac_ve_man_hinh_co_test_web(ac: Ac) -> None:
    assert ac.web, f"AC{ac.number}: story #124 là màn hình, cần ít nhất một test vitest trong web/tests"
    assert all((ROOT / f).is_file() and f.startswith("web/tests/") for f, _ in ac.web)


def test_fr26_ac1_phan_15_giay_duoc_danh_dau_cho_do_tren_prod_khong_tinh_la_da_phu() -> None:
    assert set(PENDING_PROD) == {1}
    ac1 = next(ac for ac in COVERAGE if ac.number == 1)
    assert "15 seconds" in ac1.text
    assert "#238" in PENDING_PROD[1] and "chưa được đo" in PENDING_PROD[1]
    tdd = _read("specs/232-doc-tin-mo-hinh/tdd.md")
    assert "Đo trên prod" in tdd


def test_fr26_web_defines_chi_khop_tieu_de_it_chinh_xac_khong_khop_doan_chu_bat_ky() -> None:
    assert _web_defines(WEB_SCREEN, "AC: dán tin mới thay kết quả cũ")
    assert not _web_defines(WEB_SCREEN, "dán tin mới thay kết quả")  # đoạn đầu của tiêu đề
    assert not _web_defines(WEB_SCREEN, "Nên đưa lên đầu CV")  # chỉ là chữ trong một test khác
