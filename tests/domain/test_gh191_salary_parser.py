"""AD-10, AD-5, AD-11 — `parse_salary` (#191, DEC-10 #136): một giá trị VND một tháng gross cho mỗi tin, hoặc `None`."""

from dataclasses import replace

import pytest

from haido_core.config import load_rules
from haido_core.domain.salary import parse_salary


def _parse(text: str | None) -> int | None:
    return parse_salary(text, load_rules().salary)


TR = 1_000_000


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # khoảng "A - B" -> trung điểm
        ("12 - 18 triệu", 15 * TR),  # topcv
        ("7000000-9000000 VND", 8 * TR),  # careerlink
        ("15tr-50tr ₫/tháng", 32_500_000),  # vietnamworks
        ("15000000-25000000 VND", 20 * TR),  # itnavi
        ("$ 40tr-50tr /tháng", 45 * TR),  # "tr" là triệu: đơn vị thắng "$" lạc
    ],
)
def test_ad10_gh191_ac1_dinh_dang_khoang_la_trung_diem(text: str, expected: int | None) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Từ 5 triệu", 5 * TR),  # topcv
        ("Từ 15tr ₫/tháng", 15 * TR),  # vietnamworks
        ("5000000- VND", 5 * TR),  # careerlink: "A-" là từ A
        ("From 20 triệu", 20 * TR),
    ],
)
def test_ad10_gh191_ac1_tu_a_la_a(text: str, expected: int) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Tới 75 triệu", 67_500_000),  # topcv: 75 x 0,9
        ("Tới 50tr ₫/tháng", 45 * TR),  # vietnamworks
        ("Up to 30 triệu", 27 * TR),
        ("Tới 30 triệu", 27 * TR),  # ví dụ của DEC-10
    ],
)
def test_ad10_gh191_ac1_toi_b_la_chin_muoi_phan_tram_cua_b(text: str, expected: int) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0.0 - 45 triệu", 40_500_000),  # thật trên prod: cận dưới đúng 0 là "Tới B" (45 x 0,9)
        ("0 - 20 triệu", 18 * TR),
        ("0 - 30tr ₫/tháng", 27 * TR),
        ("0.1 - 3 triệu", 1_550_000),  # thật trên prod: 0,1 không phải 0, vẫn là trung điểm
        ("1 - 3 triệu", 2 * TR),
    ],
)
def test_ad10_gh191_ac1_can_duoi_bang_khong_la_toi_b(text: str, expected: int) -> None:
    assert _parse(text) == expected


def test_ad10_gh191_phien_ban_parser_ghim_salary_1() -> None:
    # Đổi BẤT KỲ ca nào của bảng ca ở file này (hoặc luật trong salary.py) thì phải nâng `[salary].parser_version` ở config/rules.toml.
    assert load_rules().salary.version == "salary-1"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("300tr-400tr ₫/năm", 29_166_667),  # 350 triệu / 12, làm tròn nửa lên
        ("Từ 185tr ₫/năm", 15_416_667),  # 185 / 12
        ("Tới 450tr ₫/năm", 33_750_000),  # 450 x 0,9 / 12
    ],
)
def test_ad10_gh191_ac1_theo_nam_chia_12(text: str, expected: int) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "$ 500-2,000 /tháng",  # vietnamworks
        "1,300 - 1,500 USD",  # topcv
        "Tới $ 1,500 /tháng",
        "Tới 1,200 USD",
        "500-1500 USD",
        "$ 9,000-18,000 /năm",
    ],
)
def test_ad10_gh191_ac1_usd_khong_co_gia_tri_vi_chua_co_ty_gia(text: str) -> None:
    assert _parse(text) is None  # tỷ giá của snapshot chưa có (#104)


@pytest.mark.parametrize(
    "text",
    [
        "Thỏa thuận",
        "Thoả thuận",
        "Thương lượng",
        "Cạnh tranh",
        "Negotiable",
        "Competitive",
        "Sign in to view salary",
        "",
        "   ",
        None,
    ],
)
def test_ad10_gh191_ac1_an_hoac_thoa_thuan_khong_phai_la_ghi_luong(text: str | None) -> None:
    assert _parse(text) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1 triệu", 1 * TR),  # đúng cận dưới: nhận
        ("500 triệu", 500 * TR),  # đúng cận trên: nhận
        ("0,9 triệu", None),  # dưới cận dưới
        ("501 triệu", None),  # trên cận trên
        ("18-30 ₫/tháng", None),  # thật trên prod: 24 đồng, ngoài cận
        ("Từ 600tr ₫/năm", 50 * TR),  # cận tính SAU khi chia 12
        ("Từ 7000tr ₫/năm", None),  # 583 triệu / tháng: ngoài cận
    ],
)
def test_ad10_gh191_ac1_can_cua_cau_hinh_tinh_sau_quy_doi(text: str, expected: int | None) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12,5 triệu", 12_500_000),
        ("12.5 - 15 triệu", 13_750_000),
        ("TỪ 10 TRIỆU", 10 * TR),
        ("10 - 20 trieu", 15 * TR),
        ("Lương: 25 triệu", 25 * TR),  # một số không có từ khóa là chính số đó
    ],
)
def test_ad10_gh191_ac1_cach_viet_khac_cua_cung_mot_dinh_dang(text: str, expected: int) -> None:
    assert _parse(text) == expected


@pytest.mark.parametrize("text", ["10 - 20 - 30 triệu", "abc", "triệu"])
def test_ad10_gh191_ac1_chuoi_khong_doc_duoc_la_none_khong_nem_loi(text: str) -> None:
    assert _parse(text) is None


def test_ad10_gh191_he_so_toi_b_doc_tu_config_khong_hang_so() -> None:
    cfg = replace(load_rules().salary, upto_factor=0.8)
    assert parse_salary("Tới 50 triệu", cfg) == 40 * TR


def test_ad10_gh191_can_doc_tu_config_khong_hang_so() -> None:
    cfg = replace(load_rules().salary, max_vnd_month=20 * TR)
    assert parse_salary("30 triệu", cfg) is None
    assert parse_salary("20 triệu", cfg) == 20 * TR


def test_ad5_gh191_cung_mot_chuoi_luon_ra_cung_mot_so() -> None:
    texts = ["12 - 18 triệu", "Tới 75 triệu", "300tr-400tr ₫/năm", "Thỏa thuận"]
    assert [_parse(t) for t in texts] == [_parse(t) for t in texts] == [15 * TR, 67_500_000, 29_166_667, None]
