"""Dựng `data` của `GET /api/v1/skill-pairs` từ số đếm cặp của một vai trò (#184, US-A8 #117).

Một chỗ duy nhất đặt trạng thái, thứ tự, giới hạn và bộ lọc, để bản giả và bản thật (`StatMarket`) ra cùng hình. Hàm chỉ nhận số đã đếm
(không đọc bảng tin, AD-7).
"""

import logging
from collections.abc import Iterable

from haido_api.schemas.market import PAIR_LIMIT, SkillPair, SkillPairsData, SkillRef
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import SKILL_COUNT, CellMeta, Stat
from haido_core.domain.population import NATIONWIDE
from haido_core.vocab.skills import find_seed_skill

LEVEL = "entry"

_log = logging.getLogger(__name__)


def cell_id_for(role: str) -> str:
    return f"{NATIONWIDE}.{role}.{LEVEL}"


def skill_ref(code: str) -> SkillRef:
    """Mã và tên hiển thị của bộ từ vựng. Mã lạ là lỗi dữ liệu (bảng chứa mã ngoài từ vựng), không phải lỗi của người gọi."""
    seed = find_seed_skill(code)
    if seed is None:
        raise ValueError(f"Mã kỹ năng {code!r} không có trong bộ từ vựng.")
    return SkillRef(code=seed.code, name=seed.name_vi)


def build_skill_pairs(
    *,
    role: str,
    cell_n: int,
    seniority_mix: dict[str, int],
    scanned: int,
    pairs: Iterable[tuple[str, str, int]],
    skill: str | None,
    min_sample: int,
) -> tuple[SkillPairsData, CellMeta]:
    """`pairs` là `(skill_a, skill_b, n_both)` với `skill_a < skill_b`; `scanned` là số cụm đã quét (mẫu số), `cell_n` là `n` của ô entry.

    Dưới `min_sample` thì `not_enough_data`, `pairs` rỗng (`suppression_for`, ngưỡng của cấu hình). Đủ mẫu: lọc theo `skill` (kỹ năng đó
    đứng đầu cặp), sắp theo số cụm giảm dần rồi `(skills[0].code, skills[1].code)` tăng dần, cắt ở `PAIR_LIMIT`.

    Raises:
        ValueError: một cặp sai thứ tự mã, có `n_both` ngoài khoảng 1..`scanned`, hoặc mã lọc ngoài bộ từ vựng (mã đã lưu mà không còn trong từ vựng thì bỏ cặp đó, ghi cảnh báo).
    """
    cell_id = cell_id_for(role)
    display = suppression_for(MeasureKind.PAIR_SHARE, scanned, min_sample=min_sample)
    cell = CellMeta(
        n=cell_n,
        fallback_label=None,
        seniority_mix=dict(seniority_mix),
        n_by_measure={SKILL_COUNT: scanned},
        insufficient_by_measure={SKILL_COUNT: display is DisplayState.NULL_DATA},
    )
    picked = skill_ref(skill) if skill is not None else None
    base = {"role": role, "level": LEVEL, "cell_id": cell_id, "n": scanned, "n_entry": cell_n, "skill": picked}
    if display is DisplayState.NULL_DATA:
        return SkillPairsData(status="not_enough_data", pairs=[], **base), cell
    rows: list[tuple[int, str, str]] = []
    for a, b, count in pairs:
        if not a < b or not 1 <= count <= scanned:
            raise ValueError(f"Cặp ({a}, {b}) của vai trò {role} sai: cần a < b và 1 <= n_both <= {scanned}, nhận n_both = {count}.")
        if find_seed_skill(a) is None or find_seed_skill(b) is None:
            # Mã đã lưu mà bộ từ vựng hiện hành không còn: bỏ trước khi xếp hạng và cắt, không làm hỏng cả route.
            _log.warning("Bỏ cặp (%s, %s) của vai trò %s: mã không còn trong bộ từ vựng.", a, b, role)
            continue
        if skill is None or skill == a:
            rows.append((count, a, b))
        elif skill == b:
            rows.append((count, b, a))
    rows.sort(key=lambda r: (-r[0], r[1], r[2]))
    data = SkillPairsData(
        status="ok",
        pairs=[
            SkillPair(
                skills=[skill_ref(first), skill_ref(second)],
                count=count,
                share=Stat(value=count / scanned, kind=MeasureKind.PAIR_SHARE, display=display, cell_id=cell_id),
            )
            for count, first, second in rows[:PAIR_LIMIT]
        ],
        **base,
    )
    return data, cell
