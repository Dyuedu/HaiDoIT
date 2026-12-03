"""Dựng response `GET /api/v1/city-detail` từ số đếm thô của các ô thành phố (FR-34, #180, #181).

Bản giả (`FakeMarket`) và bản thật (`StatMarket`) cùng gọi `build_city_detail`: một bên đọc số đếm từ fixture, một bên từ
`stat_cells`, nên hình và luật hiển thị không thể lệch nhau. Hàm không đụng cơ sở dữ liệu và không đếm lại tin: mọi `n` là
số đã ghi bởi `aggregate` (AD-7).

Mã ô theo quy ước của `city-shares`: `<phạm vi>.<vai trò>[.<cấp>][.y<N>]`, với vai trò `all` là mọi vai trò.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from haido_api.market_source import UnknownCell
from haido_api.schemas.market import (
    WORK_MODEL_UNSTATED_NOTE,
    CityDetailData,
    CityDetailRoleRow,
    CityEntryShare,
    CityWorkModel,
)
from haido_core.config import ALL_LEVELS, ANY_YEARS
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import WORK_MODEL_STATED, CellMeta, Stat

ALL_ROLES = "all"
ENTRY_GROUP = "entry"


@dataclass(frozen=True, slots=True)
class CityCell:
    """Một ô thành phố của `stat_cells`: `n`, cơ cấu cấp và số cụm theo kiểu làm việc.

    `work` là `(remote, hybrid, onsite, unstated)` cộng bằng `n`; `None` là chưa đo (ô ghi trước migration 0011). Bốn số NULL
    một phần (có số lẫn `None`) là dữ liệu hỏng: chỉ bị bắt khi ô này là ô `work_model` đang đọc.
    """

    n: int
    seniority_mix: Mapping[str, int]
    work: tuple[int | None, int | None, int | None, int | None] | None = None


def cell_id(city: str, role: str, level: str, years: str) -> str:
    return f"{city}.{role}" + ("" if level == ALL_LEVELS else f".{level}") + ("" if years == ANY_YEARS else f".y{years}")


def build_city_detail(
    *,
    city: str,
    level: str,
    years: str,
    role: str | None,
    roles: Sequence[str],
    cells: Mapping[tuple[str, str], CityCell],
    min_sample: int,
    snapshot_date: date | None,
) -> tuple[CityDetailData, dict[str, CellMeta]]:
    """`cells` khóa theo `(cấp, vai trò)` của một thành phố ở một mốc số năm: cấp `level` và `all` và `entry` (mọi vai trò
    và từng vai trò). `roles` là vai trò của `config/rules.toml`.

    Raises:
        UnknownCell: thành phố không có tin nào ở bộ lọc, hoặc `role` không có tin nào ở thành phố.
        RuntimeError: số đếm hỏng (ô entry nhiều hơn ô mọi cấp, số kiểu làm việc của ô đang đọc NULL một phần hoặc không
            cộng bằng `n`). Thiếu ô mọi cấp hoặc ô entry không phải lỗi: tỷ lệ người mới là `null_data`.
    """
    total = cells.get((level, ALL_ROLES))
    if total is None or total.n == 0:
        raise UnknownCell("Thành phố đã chọn không có tin nào ở bộ lọc này của snapshot này.", snapshot_date=snapshot_date)
    role_cells = {r: c for r in roles if (c := cells.get((level, r))) is not None and c.n > 0}
    if role is not None and role not in role_cells:
        raise UnknownCell("Vai trò đã chọn không có tin nào ở thành phố này.", snapshot_date=snapshot_date)

    total_id = cell_id(city, ALL_ROLES, level, years)
    metas: dict[str, CellMeta] = {total_id: _meta(total)}
    rows: list[CityDetailRoleRow] = []
    for r in sorted(role_cells, key=lambda r: (-role_cells[r].n, r)):
        c, rid = role_cells[r], cell_id(city, r, level, years)
        display = suppression_for(MeasureKind.COMPOSITION_SHARE, c.n, min_sample=min_sample)
        share = Stat(value=c.n / total.n, kind=MeasureKind.COMPOSITION_SHARE, display=display, cell_id=rid)
        rows.append(CityDetailRoleRow(role=r, cell_id=rid, share=share))
        metas[rid] = _meta(c)

    entry_share = _entry_share(city, level, years, cells, metas, min_sample)
    work_cell = role_cells[role] if role is not None else total
    work_id = cell_id(city, role or ALL_ROLES, level, years)
    work_model = _work_model(work_cell, work_id, min_sample, metas)
    data = CityDetailData(
        city=city, level=level, years=years, role=role, total_cell_id=total_id, roles=rows,
        entry_share=entry_share, work_model=work_model,
    )
    return data, metas


def _meta(cell: CityCell, n_by_measure: Mapping[str, int] | None = None, min_sample: int = 0) -> CellMeta:
    measures = dict(n_by_measure or {})
    return CellMeta(
        n=cell.n, fallback_label=None, seniority_mix=dict(cell.seniority_mix),
        n_by_measure=measures, insufficient_by_measure={k: v < min_sample for k, v in measures.items()},
    )


def _entry_share(
    city: str, level: str, years: str, cells: Mapping[tuple[str, str], CityCell], metas: dict[str, CellMeta], min_sample: int
) -> CityEntryShare:
    """Tử số là ô `entry` và mẫu số là ô mọi cấp, cả hai mọi vai trò, bất kể `level` đang lọc.

    Thiếu một trong hai ô (snapshot chưa đủ ô) thì tỷ lệ là `null_data`, không ném lỗi; ô thiếu ghi vào meta với `n = 0`.
    """
    all_cell, entry_cell = cells.get((ALL_LEVELS, ALL_ROLES)), cells.get((ENTRY_GROUP, ALL_ROLES))
    all_id, entry_id = cell_id(city, ALL_ROLES, ALL_LEVELS, years), cell_id(city, ALL_ROLES, ENTRY_GROUP, years)
    if all_cell is not None and entry_cell is not None and entry_cell.n > all_cell.n:
        raise RuntimeError(f"Ô {entry_id} có {entry_cell.n} tin, nhiều hơn {all_cell.n} tin của {all_id}.")
    metas.setdefault(all_id, _meta(all_cell or CityCell(0, {})))
    metas.setdefault(entry_id, _meta(entry_cell or CityCell(0, {})))
    if all_cell is None or entry_cell is None:
        display, value = DisplayState.NULL_DATA, None
    else:
        display = suppression_for(MeasureKind.LEVEL_SHARE, all_cell.n, min_sample=min_sample)
        value = None if display is DisplayState.NULL_DATA else entry_cell.n / all_cell.n
    ref = entry_id if all_cell is not None and entry_cell is None else all_id  # ô thiếu có `n = 0`, khớp `null_data`
    stat = Stat(value=value, kind=MeasureKind.LEVEL_SHARE, display=display, cell_id=ref)
    return CityEntryShare(share=stat, entry_cell_id=entry_id, all_cell_id=all_id)


def _work_model(cell: CityCell, cell_id_: str, min_sample: int, metas: dict[str, CellMeta]) -> CityWorkModel:
    if cell.work is None:
        return CityWorkModel(status="not_measured", cell_id=cell_id_, remote=None, hybrid=None, onsite=None, unstated=None, note=None,
            mostly_unstated=None,
        )
    if any(c is None for c in cell.work):
        raise RuntimeError(f"Số kiểu làm việc của ô {cell_id_} NULL một phần.")
    remote, hybrid, onsite, unstated = cell.work  # type: ignore[misc]
    stated = remote + hybrid + onsite
    if stated + unstated != cell.n:
        raise RuntimeError(f"Kiểu làm việc của ô {cell_id_} cộng {stated + unstated}, không bằng n = {cell.n}.")
    # Cỡ mẫu của ba kiểu có ghi là số tin có ghi (n_with_value, AD-17); `unstated` chia cho `n` của ô nên theo `n` của ô.
    metas[cell_id_] = _meta(cell, {WORK_MODEL_STATED: stated}, min_sample)

    def stat(count: int, kind: MeasureKind, n: int) -> Stat:
        display = suppression_for(kind, n, min_sample=min_sample)
        value = None if display is DisplayState.NULL_DATA else count / cell.n
        return Stat(value=value, kind=kind, display=display, cell_id=cell_id_)

    def work(count: int) -> Stat:
        return stat(count, MeasureKind.WORK_MODEL_SHARE, stated)

    return CityWorkModel(
        status="measured", cell_id=cell_id_, remote=work(remote), hybrid=work(hybrid), onsite=work(onsite),
        unstated=stat(unstated, MeasureKind.COMPOSITION_SHARE, cell.n),
        note=WORK_MODEL_UNSTATED_NOTE, mostly_unstated=unstated * 2 > cell.n,
    )


__all__ = ["CityCell", "build_city_detail", "cell_id"]
