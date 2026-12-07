"""Dựng `data` của `GET /api/v1/language-shares` từ số đếm của một vai trò (#175, US-A6 #115).

Một chỗ duy nhất đặt trạng thái, chia phần trăm và dựng ô của response, để bản giả và bản thật (`StatMarket`) ra cùng hình. Hàm chỉ nhận
số đã đếm (không đọc bảng tin, AD-7) và không nhận chữ nào của JD (AD-11).
"""

from collections.abc import Mapping

from haido_api.schemas.market import LanguageBucket, LanguageShare, LanguageSharesData
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import LANGUAGE_SCANNED, CellMeta, Stat
from haido_core.domain.language_shares import apportion_percent, share_values
from haido_core.domain.languages import LANGUAGES
from haido_core.domain.population import NATIONWIDE

LEVEL = "entry"


def cell_id_for(role: str) -> str:
    return f"{NATIONWIDE}.{role}.{LEVEL}"


def build_language_shares(
    *,
    role: str,
    cell_n: int,
    seniority_mix: Mapping[str, int],
    scanned: int,
    counts: Mapping[str, tuple[int, int]],
    min_sample: int,
) -> tuple[LanguageSharesData, CellMeta]:
    """`counts[ngôn ngữ] = (n_required, n_plus)`; `scanned` là số cụm đã quét (mẫu số), `cell_n` là `n` của ô entry.

    Dưới `min_sample` thì `not_enough_data`, không có tỷ trọng (`suppression_for`, ngưỡng của cấu hình). Đủ mẫu thì ba số đếm của mỗi
    ngôn ngữ (`required`, `plus`, `scanned - required - plus`) chia bằng `apportion_percent` rồi `share_values`, nên cộng đúng 1,0.

    Raises:
        ValueError: thiếu ngôn ngữ, hoặc số đếm của một ngôn ngữ vượt `scanned`.
    """
    cell_id = cell_id_for(role)
    display = suppression_for(MeasureKind.LANGUAGE_SHARE, scanned, min_sample=min_sample)
    cell = CellMeta(
        n=cell_n,
        fallback_label=None,
        seniority_mix=dict(seniority_mix),
        n_by_measure={LANGUAGE_SCANNED: scanned},
        insufficient_by_measure={LANGUAGE_SCANNED: display is DisplayState.NULL_DATA},
    )
    if display is DisplayState.NULL_DATA:
        data = LanguageSharesData(role=role, level=LEVEL, cell_id=cell_id, status="not_enough_data", n=scanned, n_entry=cell_n, languages=[])
        return data, cell
    languages = []
    for code in LANGUAGES:
        required, plus = counts[code]
        absent = scanned - required - plus
        if required < 0 or plus < 0 or absent < 0:
            raise ValueError(f"Số đếm ngoại ngữ {code} của vai trò {role} vượt mẫu: {required} + {plus} > {scanned}.")
        buckets = []
        values = share_values(apportion_percent((required, plus, absent)))
        for count, value in zip((required, plus, absent), values, strict=True):
            buckets.append(
                LanguageBucket(
                    count=count, share=Stat(value=value, kind=MeasureKind.LANGUAGE_SHARE, display=display, cell_id=cell_id)
                )
            )
        languages.append(LanguageShare(language=code, required=buckets[0], plus=buckets[1], absent=buckets[2]))
    data = LanguageSharesData(role=role, level=LEVEL, cell_id=cell_id, status="ok", n=scanned, n_entry=cell_n, languages=languages)
    return data, cell
