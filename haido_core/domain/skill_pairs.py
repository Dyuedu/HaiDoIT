"""Cặp kỹ năng cùng xuất hiện ở ô entry toàn quốc, thưa (#185, US-A8 #117, AD-5).

Hàm thuần. Nhận các tin đã phân loại cùng tập mã kỹ năng của chúng (`CountedPosting.skills`) và các ô của
`aggregate_city_shares`, trả một hàng cho mỗi cặp (a, b) của mỗi vai trò, ô nhóm `entry` toàn quốc, số năm `any`, chỉ cặp có `n_both >= 1`.

Dân số, quy tắc hợp và mẫu số đúng như `skill_rates` (cùng cửa sổ `postings_in_window`, cùng cụm `cluster_id`, cùng cách khớp ô
`matches_cell`): một cụm có kỹ năng X khi BẤT KỲ tin nào của cụm khớp ô và đã quét nhắc X, cụm đếm một lần; mẫu số `n_scanned` là số cụm
đã quét của ô, bằng `n_scanned` của `stat_skill_rates` ở cùng ô. Chỉ mã trong từ vựng.

Cặp (a, b) có `a < b` theo thứ tự mã; `n_both` là số cụm đã quét có cả hai. Vai trò có `n_scanned` dưới `min_sample` (ngưỡng
của `display_policy`, quyết bằng `suppression_for`) không có hàng nào. Vai trò `all` không phải vai trò: không có hàng.

Hàm kiểm lại `n` bằng cách đếm cụm và từ chối nếu lệch `n` của ô (cùng quy tắc với `skill_rates`). Không phải phép của REGISTRY.md: bảng này
không có ô thống kê riêng, chỉ đọc cùng dân số của ô entry.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from itertools import combinations

from haido_core.domain.aggregate import ANY_YEARS, CellRow
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.population import (
    ALL,
    NATIONWIDE,
    CountedPosting,
    matches_cell,
    postings_in_window,
)
from haido_core.domain.registry import CellKey

ENTRY_GROUP = "entry"
"""Nhóm cấp bậc của US-A8: Intern, Fresher, Junior (`level_groups.entry` của `config/rules.toml`)."""


@dataclass(frozen=True, slots=True)
class SkillPairRow:
    """Một cặp kỹ năng ở ô entry toàn quốc của một vai trò. Khóa ô cùng `snapshot_id` của bước gọi."""

    role: str
    skill_a: str
    skill_b: str
    n_both: int
    n_scanned: int
    vocab_version: str


def aggregate_skill_pairs(
    snapshot_id: date,
    postings: Sequence[CountedPosting],
    cells: Sequence[CellRow],
    *,
    skills: Sequence[str],
    window_days: int,
    level_groups: Mapping[str, Sequence[str]],
    min_sample: int,
    vocab_version: str,
    group: str = ENTRY_GROUP,
) -> tuple[SkillPairRow, ...]:
    """Hàng của mọi ô `group` toàn quốc, số năm `any` trong `cells`, theo thứ tự ô rồi (skill_a, skill_b).

    Raises:
        ValueError: `group` không có trong `level_groups`, hoặc `n` của một ô không bằng số cụm đếm lại.
    """
    if group not in level_groups:
        raise ValueError(f"Nhóm cấp bậc {group!r} không có trong level_groups.")
    levels = tuple(level_groups[group])
    clusters: dict[str, list[CountedPosting]] = {}
    for posting in postings_in_window(postings, snapshot_id, window_days):
        clusters.setdefault(posting.cluster_id, []).append(posting)
    vocab = frozenset(skills)
    day = snapshot_id.isoformat()
    rows: list[SkillPairRow] = []
    for cell in cells:
        if cell.scope != NATIONWIDE or cell.years != ANY_YEARS or cell.seniority != group or cell.role == ALL:
            continue
        keys = tuple(CellKey(day, cell.role, None, level, NATIONWIDE) for level in levels)
        n = 0
        scanned = 0
        counts: Counter[tuple[str, str]] = Counter()
        for members in clusters.values():
            hit = [p for p in members if any(matches_cell(p, key) for key in keys)]
            if not hit:
                continue
            n += 1
            known = [p.skills for p in hit if p.skills is not None]
            if not known:
                continue
            scanned += 1
            counts.update(combinations(sorted(frozenset().union(*known) & vocab), 2))
        if n != cell.n:
            raise ValueError(f"n của ô ({cell.role}, {cell.seniority}) là {cell.n}, đếm lại được {n}: không khớp.")
        if suppression_for(MeasureKind.PAIR_SHARE, scanned, min_sample=min_sample) is DisplayState.NULL_DATA:
            continue
        rows.extend(
            SkillPairRow(cell.role, a, b, n_both, scanned, vocab_version) for (a, b), n_both in sorted(counts.items())
        )
    return tuple(rows)
