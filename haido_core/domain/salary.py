"""Giải chữ lương đăng tuyển của một tin thành một số: VND một tháng gross (#191, DEC-10 #136, AD-10, AD-11).

Hàm thuần, chạy ở bước `ingest` lúc chữ lương còn trong bộ nhớ; kho chỉ nhận số đã giải (không có chữ lương). Luật của DEC-10:

- khoảng "A - B" góp trung điểm (A + B) / 2; cận dưới đúng 0 ("0.0 - 45 triệu", thật trên prod) là "Tới B";
- "Từ A", "From A" và "A-" (CareerLink: "5000000- VND") góp A; một số không có từ khóa là chính số đó;
- "Tới B", "Up to B" góp B nhân `upto_factor` (0,9);
- theo năm ("/năm") chia 12;
- USD không có giá trị: tỷ giá của snapshot chưa có (#104). Đơn vị "tr", "triệu", "VND", "₫" thắng dấu "$" lạc
  ("$ 40tr-50tr /tháng" là VND);
- "Thỏa thuận", "Thương lượng", "Cạnh tranh", "Negotiable", "Competitive", "Sign in to view salary" và chuỗi rỗng không có số nào nên
  không phải là ghi lương;
- sau khi quy đổi, giá trị ngoài `[min_vnd_month, max_vnd_month]` của cấu hình coi như không ghi lương ("18-30 ₫/tháng").

Chuỗi không đọc được (ba số trở lên, số sai khuôn dạng) là `None`, không ném lỗi: một tin lạ không được làm hỏng cả lượt ingest.
Kết quả làm tròn nửa lên về đồng. Mọi hằng số nằm ở `[salary]` của `config/rules.toml`.
"""

import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal

from haido_core.config import SalaryConfig

_NUMBER = re.compile(r"\d[\d.,]*\d|\d")
_THOUSANDS = re.compile(r"\d{1,3}(?:[.,]\d{3})+")
_DECIMAL = re.compile(r"\d+[.,]\d{1,2}")
_MILLION_UNIT = re.compile(r"\d\s*(?:trieu|tr)\b")
_VND_UNIT = re.compile(r"\bvnd\b|₫|\bdong\b")
_USD_UNIT = re.compile(r"\$|\busd\b")
_YEARLY = re.compile(r"/\s*(?:nam|year|yr)\b|\b(?:per year|yearly|annual|annually|per annum)\b")
_UP_TO = re.compile(r"\b(?:toi|toi da|den|up to|upto|max)\b")
_MILLION = Decimal(1_000_000)


def _fold(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt: "Tới" thành "toi", "triệu" thành "trieu"."""
    decomposed = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).lower()


def _number(token: str) -> Decimal | None:
    if token.isdigit():
        return Decimal(token)
    if _THOUSANDS.fullmatch(token):
        return Decimal(re.sub(r"[.,]", "", token))
    if _DECIMAL.fullmatch(token):
        return Decimal(token.replace(",", "."))
    return None


def _half_up(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def parse_salary(text: str | None, cfg: SalaryConfig) -> int | None:
    """Lương VND một tháng gross của tin, hoặc `None` khi tin không ghi lương dạng số dùng được (xem đầu module)."""
    if text is None or not text.strip():
        return None
    folded = _fold(text)
    tokens = _NUMBER.findall(folded)
    if not tokens or len(tokens) > 2:
        return None
    numbers = [_number(token) for token in tokens]
    if any(n is None for n in numbers):
        return None
    amounts: list[Decimal] = [n for n in numbers if n is not None]
    million = _MILLION_UNIT.search(folded) is not None
    if not million and not _VND_UNIT.search(folded) and _USD_UNIT.search(folded):
        return None  # USD: chưa có tỷ giá (#104)
    if million:
        amounts = [n * _MILLION for n in amounts]
    if len(amounts) == 2 and amounts[0] == 0:
        value = amounts[1] * Decimal(str(cfg.upto_factor))  # "0 - B" thật trên prod ("0.0 - 45 triệu") là "Tới B"
    elif len(amounts) == 2:
        value = (amounts[0] + amounts[1]) / 2
    elif _UP_TO.search(folded):
        value = amounts[0] * Decimal(str(cfg.upto_factor))
    else:
        value = amounts[0]  # "Từ A", "A-" và một số trần đều là A
    if _YEARLY.search(folded):
        value /= 12
    result = _half_up(value)
    return result if cfg.min_vnd_month <= result <= cfg.max_vnd_month else None
