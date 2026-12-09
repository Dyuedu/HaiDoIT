"""Phân bố số năm và số kỹ năng của từng ô cho mục `market` của `posting-check` (#125, #240, #241; AD-7).

Hàm thuần. API không được tổng hợp trên bảng tin (AD-7), nên phân bố (giá trị → số cụm) tính ở bước `aggregate` và lưu ở
`stat_posting_distributions`; `StatMarket.posting_check` đọc lại thành `MarketSample` rồi gọi `build_market` như bản giả.

Dân số và ô giống hệt `skill_rates` (#101): cùng cửa sổ (`postings_in_window`), cùng cụm, cùng cách khớp ô (`matches_cell`),
chỉ ô toàn quốc, số năm `any`. Mỗi cụm khớp ô góp tối đa một giá trị cho mỗi thước đo:

- `experience_years`: số năm tối thiểu của tin khớp ô (cụm có nhiều tin thì lấy số nhỏ nhất đã ghi); cụm không ghi thì bỏ.
- `skill_count`: số mã kỹ năng khác nhau trong HỢP kỹ năng của các tin đã quét của cụm, chỉ mã trong từ vựng (cùng quy tắc hợp
  và cùng mẫu số `n_scanned` với `skill_rates`, nên tổng phân bố bằng `n_scanned` của ô). Cụm chưa quét thì bỏ.
- `salary` (VND một tháng, #191, DEC-10 #136): lương đăng tuyển đã giải ở `ingest` (`CountedPosting.salaries`). Giá trị của cụm là TRUNG VỊ
  của lương gộp từ MỌI tin thành viên của cụm nằm trong cửa sổ (một `CountedPosting` cho mỗi cụm; cấp của cụm lấy từ tin đại diện, nên
  ô là ô của cụm; số lương chẵn lấy giá trị nhỏ hơn trong hai giá trị giữa, để tất định); cụm không tin nào có lương thì bỏ, nên tổng
  phân bố là số cụm ghi lương (X của "X/30"), không phải `n` của ô.

Khóa thước đo trùng khóa của `meta.cells[...].n_by_measure` (`MARKET_MEASURE_OF` của schema). Hàng thưa: chỉ giá trị có
ít nhất một cụm.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from haido_core.domain.aggregate import ALL_LEVELS, ANY_YEARS, CellRow
from haido_core.domain.population import (
    ALL,
    NATIONWIDE,
    CountedPosting,
    matches_cell,
    postings_in_window,
)
from haido_core.domain.registry import CellKey

EXPERIENCE_YEARS = "experience_years"
SKILL_COUNT = "skill_count"
SALARY = "salary"
MEASURES = (EXPERIENCE_YEARS, SKILL_COUNT, SALARY)
"""Thứ tự thước đo của hàng; cũng là giá trị cho phép của cột `measure` (CHECK của migration 0018)."""


@dataclass(frozen=True, slots=True)
class PostingDistributionRow:
    """Số cụm của ô có giá trị `value` ở thước `measure`. Khóa ô cùng `snapshot_id` của bước gọi."""

    role: str
    seniority: str
    measure: str
    value: float
    n: int
    years: str = ANY_YEARS
    scope: str = NATIONWIDE


def aggregate_posting_distributions(
    snapshot_id: date,
    postings: Sequence[CountedPosting],
    cells: Sequence[CellRow],
    *,
    skills: Sequence[str],
    window_days: int,
    level_groups: Mapping[str, Sequence[str]] | None = None,
) -> tuple[PostingDistributionRow, ...]:
    """Hàng phân bố của mọi ô toàn quốc, số năm `any` trong `cells`, theo thứ tự ô, rồi thước đo, rồi giá trị tăng dần.

    Raises:
        ValueError: `n` của một ô không bằng số cụm đếm lại; hai số phải từ cùng một dân số.
    """
    groups = {name: tuple(members) for name, members in (level_groups or {}).items()}
    clusters: dict[str, list[CountedPosting]] = {}
    for posting in postings_in_window(postings, snapshot_id, window_days):
        clusters.setdefault(posting.cluster_id, []).append(posting)
    vocab = frozenset(skills)
    day = snapshot_id.isoformat()
    rows: list[PostingDistributionRow] = []
    for cell in cells:
        if cell.scope != NATIONWIDE or cell.years != ANY_YEARS:
            continue
        levels = (ALL,) if cell.seniority == ALL_LEVELS else groups.get(cell.seniority, (cell.seniority,))
        keys = tuple(CellKey(day, cell.role, None, level, NATIONWIDE) for level in levels)
        n = 0
        hist: dict[str, Counter[float]] = {measure: Counter() for measure in MEASURES}
        for group in clusters.values():
            hit = [p for p in group if any(matches_cell(p, key) for key in keys)]
            if not hit:
                continue
            n += 1
            stated = [p.years_min for p in hit if p.years_min is not None]
            if stated:
                hist[EXPERIENCE_YEARS][float(min(stated))] += 1
            known = [p.skills for p in hit if p.skills is not None]
            if known:
                hist[SKILL_COUNT][float(len(frozenset().union(*known) & vocab))] += 1
            paid = sorted(value for p in hit for value in p.salaries)
            if paid:
                hist[SALARY][float(paid[(len(paid) - 1) // 2])] += 1  # trung vị dưới: số chẵn lấy giá trị nhỏ của hai giá trị giữa
        if n != cell.n:
            raise ValueError(f"n của ô ({cell.role}, {cell.seniority}) là {cell.n}, đếm lại được {n}: không khớp.")
        for measure in MEASURES:
            for value in sorted(hist[measure]):
                rows.append(PostingDistributionRow(cell.role, cell.seniority, measure, value, hist[measure][value]))
    return tuple(rows)
