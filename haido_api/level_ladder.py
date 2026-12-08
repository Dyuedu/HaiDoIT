"""Dựng `data` của `GET /api/v1/level-ladder` từ số đã lưu của một vai trò (#188, US-A9 #118).

Một chỗ duy nhất đặt trạng thái của bước, thứ tự, giới hạn và cắt mã lạ, để bản giả và bản thật (`StatMarket`) ra cùng hình. Hàm chỉ nhận
số đã đếm và tỷ lệ đã lưu (không đọc bảng tin, AD-7); hiệu của hai tỷ lệ chỉ dùng để chọn và xếp kỹ năng, không đưa ra response (AD-22).
"""

import logging
from collections.abc import Mapping, Sequence
from itertools import pairwise

from haido_api.schemas.market import (
    RISE_LIMIT,
    LadderLevel,
    LadderSkill,
    LadderStep,
    LevelLadderData,
    SkillRef,
)
from haido_core.config import UNKNOWN, RulesConfig
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import SKILL_COUNT, CellMeta, Stat
from haido_core.domain.population import NATIONWIDE
from haido_core.vocab.skills import find_seed_skill

_log = logging.getLogger(__name__)


def ladder_levels(rules: RulesConfig) -> list[str]:
    """Các cấp của thang theo thứ tự của `[labels.level]`, trừ `unknown`."""
    return [code for code in rules.level_codes.values() if code != UNKNOWN]


def role_cell_id(role: str) -> str:
    return f"{NATIONWIDE}.{role}"


def level_cell_id(role: str, level: str) -> str:
    return f"{NATIONWIDE}.{role}.{level}"


def _skill_ref(code: str) -> SkillRef | None:
    seed = find_seed_skill(code)
    return None if seed is None else SkillRef(code=seed.code, name=seed.name_vi)


def build_level_ladder(
    *,
    role: str,
    levels: Sequence[str],
    n_total: int,
    seniority_mix: Mapping[str, int],
    scanned: Mapping[str, int],
    rates: Mapping[str, Mapping[str, float]],
    min_sample: int,
) -> tuple[LevelLadderData, dict[str, CellMeta]]:
    """`seniority_mix` là cơ cấu cấp của ô mọi cấp (thiếu cấp = 0 tin); `scanned[cấp]` là `n_scanned` của ô `(vai trò, cấp)`, `rates[cấp][kỹ năng]`
    là tỷ lệ đã lưu (cấp không có hàng thì thiếu khóa). Trả `data` và các mục `meta.cells` (ô của vai trò và ô của từng cấp).

    Bước là `ok` khi `n_scanned` của cả hai cấp đạt `min_sample` (`suppression_for`), không thì `not_enough_data` và `skills` rỗng. Bước `ok` lấy kỹ
    năng có tỷ lệ cấp trên lớn hơn cấp dưới, xếp theo mức tăng giảm dần, tỷ lệ cấp trên giảm dần, mã tăng dần, cắt ở `RISE_LIMIT`. Mã không còn
    trong bộ từ vựng bị bỏ trước khi xếp hạng và cắt (ghi cảnh báo). Kỹ năng thiếu ở một cấp có tỷ lệ 0 ở cấp đó.

    Raises:
        ValueError: `n_total` hoặc một cấp có `n_scanned` lớn hơn số tin của cấp, hoặc tỷ lệ ngoài 0..1. Cấp ngoài thang (không phải `unknown`) trong cơ cấu cấp bị bỏ và ghi cảnh báo, không là lỗi.
    """
    stray = set(seniority_mix) - set(levels) - {UNKNOWN}
    if stray:  # một cấp lạ không làm hỏng cả vai trò: bỏ khỏi thang và meta, ghi cảnh báo để người vận hành biết
        _log.warning("Bỏ cấp %s của vai trò %s khỏi thang: không nằm trong [labels.level].", sorted(stray), role)
        seniority_mix = {level: n for level, n in seniority_mix.items() if level not in stray}
    cells: dict[str, CellMeta] = {
        role_cell_id(role): CellMeta(
            n=n_total, fallback_label=None, seniority_mix=dict(seniority_mix), n_by_measure={}, insufficient_by_measure={}
        )
    }
    counted: list[LadderLevel] = []
    for level in levels:
        count, n_scanned = seniority_mix.get(level, 0), scanned.get(level, 0)
        if n_scanned > count:
            raise ValueError(f"Cấp {level} của vai trò {role} có n_scanned = {n_scanned} lớn hơn {count} tin của cấp.")
        cell_id = level_cell_id(role, level)
        hidden = suppression_for(MeasureKind.SKILL_RATE, n_scanned, min_sample=min_sample) is DisplayState.NULL_DATA
        cells[cell_id] = CellMeta(
            n=count,
            fallback_label=None,
            seniority_mix={level: count},
            n_by_measure={SKILL_COUNT: n_scanned},
            insufficient_by_measure={SKILL_COUNT: hidden},
        )
        counted.append(LadderLevel(level=level, count=count, cell_id=cell_id, n_scanned=n_scanned))
    steps: list[LadderStep] = []
    for lower, upper in pairwise(counted):
        enough = all(
            suppression_for(MeasureKind.SKILL_RATE, lv.n_scanned, min_sample=min_sample) is DisplayState.SHOWN for lv in (lower, upper)
        )
        if not enough:
            steps.append(LadderStep(lower=lower.level, upper=upper.level, status="not_enough_data", skills=[]))
            continue
        low, high = rates.get(lower.level, {}), rates.get(upper.level, {})
        for rate in (*low.values(), *high.values()):
            if not 0.0 <= rate <= 1.0:
                raise ValueError(f"Tỷ lệ {rate} của vai trò {role} nằm ngoài 0..1.")
        rising: list[tuple[float, float, str]] = []
        for code in set(low) | set(high):
            a, b = low.get(code, 0.0), high.get(code, 0.0)
            if not b > a:
                continue
            if find_seed_skill(code) is None:
                _log.warning("Bỏ kỹ năng %s của vai trò %s ở bước %s -> %s: mã không còn trong bộ từ vựng.", code, role, lower.level, upper.level)
                continue
            rising.append((round(b - a, 12), b, code))  # làm tròn để hai mức tăng bằng nhau về số học không lệch vì sai số float
        rising.sort(key=lambda r: (-r[0], -r[1], r[2]))
        skills: list[LadderSkill] = []
        for _, b, code in rising[:RISE_LIMIT]:
            ref = _skill_ref(code)
            assert ref is not None
            skills.append(
                LadderSkill(
                    skill=ref,
                    lower=Stat(value=low.get(code, 0.0), kind=MeasureKind.SKILL_RATE, display=DisplayState.SHOWN, cell_id=lower.cell_id),
                    upper=Stat(value=b, kind=MeasureKind.SKILL_RATE, display=DisplayState.SHOWN, cell_id=upper.cell_id),
                )
            )
        steps.append(LadderStep(lower=lower.level, upper=upper.level, status="ok", skills=skills))
    data = LevelLadderData(role=role, cell_id=role_cell_id(role), n_total=n_total, levels=counted, steps=steps)
    return data, cells
