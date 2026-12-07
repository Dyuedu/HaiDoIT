"""Tỷ trọng ngoại ngữ của ô entry toàn quốc, dày (#177, US-A6 #115, AD-5).

Hàm thuần. Nhận các tin đã phân loại cùng ngoại ngữ của chúng (`CountedPosting.languages`) và các ô của
`aggregate_city_shares`, trả một hàng cho mỗi (vai trò, ngôn ngữ) của ô nhóm `entry` toàn quốc, số năm `any`, kể cả khi số đếm là 0.

Dân số là dân số của ô: cùng cửa sổ (`postings_in_window`), cùng cụm (`cluster_id`), cùng cách khớp ô (`matches_cell`) của phép 3.

Quy tắc hợp: một cụm là `required` khi BẤT KỲ tin nào của cụm khớp ô và đã quét có ngôn ngữ đó `required`; không thì `plus` khi
có tin `plus`; không thì `absent`. Cụm vẫn đếm một lần. Mẫu số `n_scanned` chỉ gồm cụm có ít nhất một tin đã quét
(`languages` khác `None`: có văn bản JD và luật hiện hành). `n_scanned <= n` của ô; số "không nhắc" là
`n_scanned - n_required - n_plus`, không lưu.

Hàm kiểm lại `n` bằng cách đếm cụm và từ chối nếu lệch `n` của ô (cùng quy tắc với `skill_rates`).

Phần trăm chia cho người đọc ở đây (`apportion_percent`, `share_values`): API đọc bảng rồi gọi đúng hai hàm này, nên ba phần của một
ngôn ngữ cộng đúng 1,0 và web chỉ in (AD-22).
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.languages import ABSENT, PLUS, REQUIRED
from haido_core.domain.population import (
    NATIONWIDE,
    CountedPosting,
    matches_cell,
    postings_in_window,
)
from haido_core.domain.registry import CellKey

ENTRY_GROUP = "entry"
"""Nhóm cấp bậc của US-A6: Intern, Fresher, Junior (`level_groups.entry` của `config/rules.toml`)."""

_RANK = {ABSENT: 0, PLUS: 1, REQUIRED: 2}


@dataclass(frozen=True, slots=True)
class LanguageShareRow:
    """Một ngôn ngữ ở ô entry toàn quốc của một vai trò. Khóa ô cùng `snapshot_id` của bước gọi."""

    role: str
    language: str
    n_required: int
    n_plus: int
    n_scanned: int

    @property
    def n_absent(self) -> int:
        return self.n_scanned - self.n_required - self.n_plus


def aggregate_language_shares(
    snapshot_id: date,
    postings: Sequence[CountedPosting],
    cells: Sequence[CellRow],
    *,
    languages: Sequence[str],
    window_days: int,
    level_groups: Mapping[str, Sequence[str]],
    group: str = ENTRY_GROUP,
) -> tuple[LanguageShareRow, ...]:
    """Hàng của mọi ô `group` toàn quốc, số năm `any` trong `cells`, theo thứ tự ô rồi ngôn ngữ.

    Raises:
        ValueError: `group` không có trong `level_groups`, hoặc `n` của một ô không bằng số cụm đếm lại.
    """
    if group not in level_groups:
        raise ValueError(f"Nhóm cấp bậc {group!r} không có trong level_groups.")
    levels = tuple(level_groups[group])
    clusters: dict[str, list[CountedPosting]] = {}
    for posting in postings_in_window(postings, snapshot_id, window_days):
        clusters.setdefault(posting.cluster_id, []).append(posting)
    day = snapshot_id.isoformat()
    rows: list[LanguageShareRow] = []
    for cell in cells:
        if cell.scope != NATIONWIDE or cell.years != ANY_YEARS or cell.seniority != group:
            continue
        keys = tuple(CellKey(day, cell.role, None, level, NATIONWIDE) for level in levels)
        n = 0
        scanned = 0
        required = dict.fromkeys(languages, 0)
        plus = dict.fromkeys(languages, 0)
        for members in clusters.values():
            hit = [p for p in members if any(matches_cell(p, key) for key in keys)]
            if not hit:
                continue
            n += 1
            known = [dict(p.languages) for p in hit if p.languages is not None]
            if not known:
                continue
            scanned += 1
            for language in languages:
                best = max((labels.get(language, ABSENT) for labels in known), key=_RANK.__getitem__)
                if best == REQUIRED:
                    required[language] += 1
                elif best == PLUS:
                    plus[language] += 1
        if n != cell.n:
            raise ValueError(f"n của ô ({cell.role}, {cell.seniority}) là {cell.n}, đếm lại được {n}: không khớp.")
        rows.extend(
            LanguageShareRow(cell.role, language, required[language], plus[language], scanned) for language in languages
        )
    return tuple(rows)


def apportion_percent(counts: Sequence[int]) -> tuple[int, ...]:
    """Chia số đếm thành phần trăm nguyên cộng đúng 100 (phương pháp phần dư lớn nhất, Hamilton).

    Mỗi phần nhận phần nguyên của `count * 100 / tổng`; số đơn vị còn thiếu cộng cho các phần có phần dư lớn nhất, hòa thì
    phần đứng trước (thứ tự đầu vào: bắt buộc, điểm cộng, không nhắc). Toàn số nguyên nên không phụ thuộc làm tròn số thực.

    Raises:
        ValueError: có số đếm âm, hoặc tổng bằng 0.
    """
    total = sum(counts)
    if any(c < 0 for c in counts) or total <= 0:
        raise ValueError(f"Số đếm phải không âm và có tổng dương, nhận {tuple(counts)}.")
    floors = [c * 100 // total for c in counts]
    remainders = [c * 100 % total for c in counts]
    order = sorted(range(len(counts)), key=lambda i: (-remainders[i], i))
    for i in order[: 100 - sum(floors)]:
        floors[i] += 1
    return tuple(floors)


def share_values(percents: Sequence[int]) -> tuple[float, ...]:
    """Phần trăm nguyên (cộng 100) thành tỷ trọng 0–1 mà `math.fsum` cho đúng 1.0.

    Mỗi giá trị là `p / 100`. Cộng số thực của vài bộ như 0,01 + 0,29 + 0,70 lệch 1 ulp khỏi 1.0, nên khi đó phần lớn nhất
    (đứng trước nếu hòa) được thay bằng số thực kề gần nhất làm tổng đúng 1.0; lệch không quá vài ulp (cỡ 1e-16).

    Raises:
        ValueError: tổng không phải 100, hoặc có phần âm.
    """
    if sum(percents) != 100 or any(p < 0 for p in percents):
        raise ValueError(f"Phần trăm phải không âm và cộng 100, nhận {tuple(percents)}.")
    values = [p / 100 for p in percents]
    if math.fsum(values) == 1.0:
        return tuple(values)
    biggest = max(range(len(values)), key=lambda i: (percents[i], -i))
    rest = math.fsum(v for i, v in enumerate(values) if i != biggest)
    candidate = 1.0 - rest
    for _ in range(8):
        values[biggest] = candidate
        if math.fsum(values) == 1.0:
            return tuple(values)
        candidate = math.nextafter(candidate, 1.0 if math.fsum(values) < 1.0 else 0.0)
    raise ArithmeticError(f"Không chỉnh được tổng của {tuple(percents)} về đúng 1.0.")  # pragma: no cover
