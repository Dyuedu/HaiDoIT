"""Nguồn số liệu thật cho `GET /api/v1/city-shares` (#93).

Đọc `stat_city_shares` và `stat_cells` của snapshot đã công bố mới nhất, theo khóa. Không cộng
lại từ bảng tin, không đọc bảng của scraper (AD-5, cổng AD-7). Con số trả về là số đã ghi bởi bước
`aggregate`; `display` do `suppression_for` quyết, không tự so với ngưỡng ở đây.

- Snapshot đọc được là `published` hoặc `partial` mới nhất có `stat_city_shares` của cấp đã chọn và ít nhất một hàng
  `stat_sources` (thiếu nguồn thì web coi là không đọc được, nên bỏ qua và lùi về snapshot cũ đầy đủ). Snapshot công bố
  trước migration 0005 chỉ có hàng `all` và không sửa được, nên cấp khác `all` lùi về snapshot có hàng của cấp đó.
- `meta.sources` là `stat_sources` của snapshot đó, A–Z: các nguồn có ít nhất một tin được đếm trong cửa sổ 60 ngày
  (#259, DEC-12), do `aggregate` ghi, không phải các nguồn có lượt chạy ở S. `meta.sources_failed` lấy từ snapshot.
- Ngưỡng mẫu và lưu ý độ phủ lấy từ `config/rules.toml`; θ lấy từ `config/theta.toml` theo `snapshots.theta_version` của snapshot
  đã chọn (#102; NULL đọc là `theta-1`, phiên bản lạ là `RuntimeError`), và `meta.thresholds.theta_version` ghi phiên bản đó.
- Kết nối mở ở yêu cầu đầu tiên, không mở lúc import hay lúc dựng nguồn.
- Cấp bậc lọc (#163): `level` chọn hàng `seniority = level` của hai bảng; `all` là mọi cấp. Mã ô là `<scope>.<role>` ở
  `all` và `<scope>.<role>.<level>` ở cấp khác. Mẫu nhỏ theo n của ô ở cấp đã chọn.
- Vai trò không có tin nào ở snapshot đã chọn ở cấp đã chọn (n toàn quốc bằng 0) thì `UnknownCell` kèm ngày snapshot;
  không có snapshot nào đọc được cho cấp đó thì `UnknownCell` không có ngày.
- Mốc số năm (#280): `years` chọn hàng `years = years` của hai bảng, cùng cách với cấp. Mã ô thêm đuôi `.y<N>` khi
  `years` khác `any`. Ở một mốc, `data.years_unstated_cell_id` trỏ tới ô `vn.<role>[.<level>].ynone` có `n` là
  `years_unstated` của ô toàn quốc (do `aggregate` ghi, không đếm ở đây).
  Snapshot công bố trước migration 0006 chỉ có hàng `any`, nên mốc khác lùi về snapshot có hàng của mốc đó.
- Tỷ lệ kỹ năng (#151, #103, #106): `stat_skill_rates` của snapshot đọc được mới nhất (`published` hoặc `partial`, có
  nguồn, có hàng tỷ lệ). Chỉ ô toàn quốc, nhánh `all`, số năm `any`. Ô được chọn bằng phép 2 (`CellSelector`, thân hàm ở
  `haido_core/domain/cells.py`) theo `n_scanned` (AD-17), không theo `n` của ô: `meta.cells[...].n` là `n` của
  `stat_cells`, `n_by_measure.skill_count` là `n_scanned`, `fallback_label` là nhãn của phép 2. Nhóm bằng phép 4 với θ của
  `config/theta.toml` (#102): θ của phiên bản đã ghi trong snapshot, không phải θ hiện hành. Dòng chỉ gồm `core` và `common`, tỷ lệ giảm dần rồi mã. Không tập nào đủ
  ngưỡng thì dòng là kỹ năng có `n_with > 0` của ô cuối, theo mã, mọi tỷ lệ `null_data` và `group = null`. Chỉ đọc bảng
  `stat_*` theo khóa; không cộng lại từ bảng tin (AD-7).
- Chi tiết thành phố (#181): cùng snapshot với `city_shares` cho cùng cấp và số năm, vì chọn bằng đúng `_latest_readable(conn, level, years)`.
  Một truy vấn đọc các ô `stat_cells` của thành phố (phạm vi là mã thành phố) ở mốc số năm đã chọn, cấp `level`, `all` và
  `entry`; `haido_api.city_detail.build_city_detail` dựng response, cùng hàm với bản giả. Tỷ lệ entry-level luôn tính trên ô mọi cấp
  và ô `entry` của mọi vai trò, bất kể cấp lọc. Bốn cột kiểu làm việc (#164) đều NULL là `work_model.status = not_measured`;
  `haido_api.city_detail_read` là nơi duy nhất đọc bốn cột, `build_city_detail` kiểm NULL một phần chỉ ở ô `work_model` đang đọc.
  Thành phố không có ô hoặc `n = 0` ở bộ lọc là `UnknownCell` kèm ngày snapshot; chưa có snapshot nào đọc được thì không có ngày.
  Chỉ đọc `stat_cells` (và `snapshots`, `stat_sources`) theo khóa, không cộng lại từ bảng tin (AD-7).
- Màn người mới (#145, #146): snapshot đọc được mới nhất có hàng cấp `entry`. Số tin entry-level của một vai trò là
  `n` của ô `vn` ở nhóm cấp `entry` (Intern + Fresher + Junior, do `aggregate` ghi); n của vai trò là ô `vn` ở `all`.
  Mọi vai trò của `config/rules.toml` có một dòng; vai trò không có hàng ở snapshot đó là 0 tin. Tỷ lệ là `level_share`,
  dưới ngưỡng thì `null_data` theo `suppression_for`. Thứ tự dòng do máy chủ quyết như bản giả.
- Kỹ năng theo vai trò (#168, #166): cùng snapshot đọc được như tỷ lệ kỹ năng. Mỗi vai trò của `config/rules.toml` một
  dòng: tỷ lệ là `rate` của hàng entry (`n_with / n_scanned`, do `aggregate` ghi, #101). Cỡ mẫu của phép đo là
  `n_scanned`, ở `meta.cells[vn.<role>.entry].n_by_measure.skill_count`; `n` của ô là `n` của `stat_cells`. Dưới ngưỡng
  (theo `n_scanned`) thì `null_data`; vai trò không có ô entry có `n = 0`. `mentioned` là `n_with > 0` của hàng vai trò
  `all` ở cấp `all` (mọi cấp, AC 4 của #113). Kỹ năng không có hàng nào ở snapshot là `UnknownCell` kèm ngày.
  `n_scanned` lớn hơn `n` của ô, hoặc vai trò có `n_with > 0` ở cấp entry khi hàng `all` × `all` có `n_with = 0`, là dữ
  liệu hỏng (`RuntimeError`). Mã kỹ năng ngoài bộ từ vựng là `UnknownSkill`, kiểm trước khi mở kết nối. Chỉ đọc `stat_*` theo khóa (AD-7).
- Soi tin dán (#230, #234): lấy `skill_rates` của cùng ô (cùng snapshot, θ, nguồn) rồi đưa qua `haido_api.posting_match.build_match`,
  cùng hàm với bản giả, nên cùng quy ước nhóm. Cấp không có ô quay về ô mọi cấp (phép 2) bằng chính `skill_rates`, cùng nhãn như màn hồ
  sơ kỹ năng; kỹ năng dưới θ_common lấy tỷ lệ thật của ô (`raw_rates`). Vai trò không có ô nào là `UnknownCell` (404), không bao giờ
  500. `CheckUnavailable` vẫn còn trong `market_source` cho route, nhưng bản thật không ném nữa.
- So với tin tương tự (#125, #240, #241): `stat_posting_distributions` của cùng snapshot và cùng ô với `match` (sau khi quay về) thành
  `MarketSample`, rồi qua `posting_match.build_market`, cùng hàm với bản giả. `meta.cells[ô].n_by_measure` thêm `experience_years` và
  `salary` là tổng phân bố (X của "X/30"); tổng `skill_count` phải bằng `n_scanned` của tỷ lệ kỹ năng, lệch là dữ liệu hỏng (500).
  Snapshot không có hàng phân bố nào (tính trước migration 0018) thì `market` là `not_ready`; ô không có hàng ở snapshot đã tính thì
  tổng 0 (`not_enough_data`). Nguồn chưa có tỷ giá của snapshot (#104), nên tin ghi lương USD cho `market` `not_ready` thay vì đoán tỷ giá.
  D1, D3 của `warnings` (#126) đọc số của cùng phân bố qua `posting_market_signs.market_sign_inputs`, cùng hàm với bản giả.
- Lộ trình học (#216): cùng snapshot đọc được như tỷ lệ kỹ năng. Vai trò có trong
  `content/learning_path.json` (không còn bước giảng viên rà soát, DEC-14, #371) lấy ô, tỷ lệ và nhóm từ chính `skill_rates`, nên bằng `/skill-rates`; vai trò khác là
  `not_ready` ở mọi cấp, kèm ô entry. Phần ghép ở `haido_api/stat_path.py`.
"""

import threading
from collections.abc import Callable, Collection, Mapping
from datetime import date
from typing import Any

import sqlalchemy as sa
from sqlalchemy import Connection, Engine

from haido_api.city_detail import build_city_detail
from haido_api.city_detail_read import read_city_cells
from haido_api.language_shares import build_language_shares
from haido_api.level_ladder import build_level_ladder, ladder_levels
from haido_api.market_overview import OverviewCounts, build_market_overview
from haido_api.market_source import UnknownCell, UnknownSkill
from haido_api.posting_market_signs import market_sign_inputs
from haido_api.posting_match import MarketSample, build_market, build_match
from haido_api.posting_warnings import MarketSignInputs, build_warnings
from haido_api.schemas.learning_path import LearningPathData
from haido_api.schemas.market import (
    CityDetailData,
    CityShareRow,
    CitySharesData,
    LanguageSharesData,
    LevelLadderData,
    MarketOverviewData,
    NewcomerRoleRow,
    NewcomerRolesData,
    SkillLabel,
    SkillPairsData,
    SkillRateRow,
    SkillRatesData,
    SkillRoleRow,
    SkillRolesData,
)
from haido_api.schemas.posting import (
    PostingCheckData,
    PostingFacts,
    PostingMarket,
)
from haido_api.skill_pairs import build_skill_pairs
from haido_api.stat_path import (
    RolePath,
    load_paths,
    not_ready,
    ready,
)
from haido_core.config import (
    PRE_FREEZE_THETA_VERSION,
    RulesConfig,
    load_rules,
)
from haido_core.db.engine import make_read_engine
from haido_core.db.tables import (
    snapshots,
    stat_cells,
    stat_city_shares,
    stat_language_shares,
    stat_posting_distributions,
    stat_skill_pairs,
    stat_skill_rates,
    stat_sources,
)
from haido_core.domain.cells import CellSelector, CellStats
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import (
    SKILL_COUNT,
    CellMeta,
    CoverageNote,
    Envelope,
    Meta,
    SnapshotStatus,
    Stat,
    Thresholds,
)
from haido_core.domain.languages import LANGUAGES
from haido_core.domain.registry import (
    CellChoice,
    CellKey,
    CellQuery,
    SkillBand,
    SkillGroupRequest,
    SkillRate,
)
from haido_core.domain.skill_groups import SkillGrouper
from haido_core.vocab.skills import find_seed_skill

READABLE = ("published", "partial")
_VERSION_SQL = sa.text(
    "SELECT count(*)::text || ':' || coalesce(md5(string_agg("
    "snapshot_id::text || '|' || status || '|' || coalesce(closed_at::text, ''), ',' ORDER BY snapshot_id)), '') "
    "FROM haido.snapshots WHERE status <> 'open'"
)
NATIONWIDE = "vn"
ALL = "all"
ANY = "any"
ENTRY = "entry"
SKILL_SAMPLE_NOUN = "tin đọc được kỹ năng"  # `n_scanned` không phải `n` của ô: nhãn phải nói đúng con số nào
UNKNOWN_LEVEL = "unknown"
MARKET_YEARS = "experience_years"  # khóa `n_by_measure` và `measure` của `stat_posting_distributions` (#125)
MARKET_SALARY = "salary"
_MARKET_NOT_READY = PostingMarket(status="not_ready", cell_id=None, years=None, skill_count=None, salary=None, note=None)


class StatMarket:
    """Bản thật của `MarketReadModel` cho `city_shares`, `newcomer_roles` (#145, #146), `skill_rates` (#151), `skill_roles` (#168) và `learning_path` (#216)."""

    def __init__(
        self,
        *,
        engine_factory: Callable[[], Engine] | None = None,
        rules: RulesConfig | None = None,
        paths: Mapping[str, RolePath] | None = None,
    ) -> None:
        self._factory = engine_factory if engine_factory is not None else make_read_engine
        self._rules = rules if rules is not None else load_rules()
        self._paths = paths if paths is not None else load_paths()
        self._engine: Engine | None = None
        self._lock = threading.Lock()
        self._names = _display_names(self._rules)
        self._mid_and_above = _mid_and_above(self._rules)

    def _db(self) -> Engine:
        with self._lock:
            if self._engine is None:
                self._engine = self._factory()
            return self._engine

    def version(self) -> str:
        """Dấu của mọi snapshot đã chốt: ngày, trạng thái, lúc chốt (#343).

        Snapshot đã chốt không bao giờ được tính lại (`publish` từ chối chốt lại), nên số của mọi route chỉ đổi khi
        tập này đổi. Snapshot `open` không tính: route không đọc nó. Bảng một dòng mỗi ngày, query đọc cả bảng vẫn rẻ.
        """
        with self._db().connect() as conn:
            return conn.execute(_VERSION_SQL).scalar_one()

    def _thresholds(self, latest: Any) -> Thresholds:
        """Ngưỡng của response: θ của phiên bản đã ghi trong snapshot (#102), không phải θ hiện hành.

        `theta_version` NULL là snapshot tính trước đóng băng, đọc là `PRE_FREEZE_THETA_VERSION` (`theta-1`). Phiên bản không có
        trong sổ đăng ký là dữ liệu hỏng, không đoán θ khác.
        """
        rules = self._rules
        version = latest.theta_version or PRE_FREEZE_THETA_VERSION
        try:
            theta = rules.theta(version)
        except KeyError:
            raise RuntimeError(
                f"Snapshot {latest.snapshot_id.isoformat()} ghi phiên bản θ {version!r} không có trong sổ đăng ký "
                "config/theta.toml; không nhóm kỹ năng bằng θ khác."
            ) from None
        return Thresholds(
            min_sample=rules.min_sample,
            theta_core=theta.theta_core,
            theta_common=theta.theta_common,
            theta_version=theta.id,
        )

    def city_shares(self, *, role: str, level: str = ALL, years: str = ANY) -> Envelope[CitySharesData]:
        with self._db().connect() as conn:
            latest = _latest_readable(conn, level, years)
            if latest is None:
                raise UnknownCell(
                    "Chưa có snapshot nào đã công bố được tính cho cấp bậc và bộ lọc số năm này.", snapshot_date=None
                )
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            share_by_city = _shares(conn, day, role, level, years)
            cell_rows = _cells(conn, day, role, level, years)
            sources = _sources(conn, day)
        total = cell_rows.get(NATIONWIDE)
        if not share_by_city or total is None or total[0] == 0:
            raise UnknownCell("Vai trò đã chọn không có tin nào ở cấp bậc này của snapshot này.", snapshot_date=day)

        order = {city: i for i, city in enumerate(self._rules.city_codes.values())}
        cities = sorted(share_by_city, key=lambda c: (order.get(c, len(order)), c))
        min_sample = self._rules.min_sample
        # mã ô của mọi cấp và mọi số năm giữ nguyên `<scope>.<role>`
        suffix = ("" if level == ALL else f".{level}") + ("" if years == ANY else f".y{years}")
        rows = []
        for city in cities:
            cell_id = f"{city}.{role}{suffix}"
            if city not in cell_rows:
                raise RuntimeError(f"stat_cells thiếu ô {cell_id} của snapshot {day.isoformat()}.")
            display = suppression_for(MeasureKind.COMPOSITION_SHARE, cell_rows[city][0], min_sample=min_sample)
            share = Stat(value=share_by_city[city], kind=MeasureKind.COMPOSITION_SHARE, display=display, cell_id=cell_id)
            rows.append(CityShareRow(city=city, share=share))
        total_cell_id = f"{NATIONWIDE}.{role}{suffix}"
        cells = {
            f"{scope}.{role}{suffix}": CellMeta(
                n=n,
                fallback_label=None,
                seniority_mix=mix,
                n_by_measure={},
                insufficient_by_measure={},
            )
            for scope, (n, mix, _) in ((NATIONWIDE, total), *((c, cell_rows[c]) for c in cities))
        }
        unstated_cell_id = None
        if years != ANY:
            level_part = "" if level == ALL else f".{level}"
            unstated_cell_id = f"{NATIONWIDE}.{role}{level_part}.ynone"
            cells[unstated_cell_id] = CellMeta(
                n=total[2], fallback_label=None, seniority_mix={}, n_by_measure={}, insufficient_by_measure={}
            )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources))))
                for n in self._rules.coverage_notes
            ],
            cells=cells,
        )
        data = CitySharesData(
            role=role,
            level=level,
            years=years,
            years_unstated_cell_id=unstated_cell_id,
            total_cell_id=total_cell_id,
            rows=rows,
        )
        return Envelope[CitySharesData](data=data, meta=meta)

    def city_detail(
        self, *, city: str, level: str = ENTRY, years: str = ANY, role: str | None = None
    ) -> Envelope[CityDetailData]:
        with self._db().connect() as conn:
            latest = _latest_readable(conn, level, years)
            if latest is None:
                raise UnknownCell(
                    "Chưa có snapshot nào đã công bố được tính cho cấp bậc và bộ lọc số năm này.", snapshot_date=None
                )
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            cells = read_city_cells(conn, day, city, level, years)
            sources = _sources(conn, day)
        data, metas = build_city_detail(
            city=city, level=level, years=years, role=role, roles=self._rules.roles, cells=cells,
            min_sample=self._rules.min_sample, snapshot_date=day,
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in self._rules.coverage_notes
            ],
            cells=metas,
        )
        return Envelope[CityDetailData](data=data, meta=meta)

    def skill_rates(
        self, *, role: str, level: str, have: Collection[str] = ()
    ) -> Envelope[SkillRatesData]:
        rules = self._rules
        min_sample = rules.min_sample
        with self._db().connect() as conn:
            latest = _latest_with_skill_rates(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có tỷ lệ kỹ năng.", snapshot_date=None)
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            if role not in rules.roles:
                raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=day)
            stats = _skill_cell_stats(conn, day, role)
            sources = _sources(conn, day)

            def lookup(cell: CellKey) -> CellStats | None:
                if cell.scope != NATIONWIDE or cell.branch not in (None, ALL):
                    return None
                return stats.get(cell.seniority or ALL)

            selector = CellSelector(
                lookup,
                level_groups=rules.level_groups,
                names=self._names,
                mid_and_above=self._mid_and_above,
                sample_noun=SKILL_SAMPLE_NOUN,
            )
            query = CellQuery(CellKey(day.isoformat(), role, ALL, level, NATIONWIDE), min_sample)
            choice = selector.select_cell(query)
            assert isinstance(choice, CellChoice)
            chosen_level = choice.cell.seniority or ALL
            chosen = stats.get(chosen_level)
            if chosen is None or chosen.n == 0:
                raise UnknownCell("Vai trò đã chọn không có tin nào ở cấp bậc này của snapshot này.", snapshot_date=day)
            rate_rows = _skill_rate_rows(conn, day, role, chosen_level)
            if not rate_rows:
                raise UnknownCell(
                    f"Snapshot {day.isoformat()} có ô thống kê của vai trò đã chọn nhưng chưa có tỷ lệ kỹ năng nào.",
                    snapshot_date=day,
                )

        cell_id = f"{NATIONWIDE}.{role}" + ("" if chosen_level == ALL else f".{chosen_level}")
        scanned = choice.n
        enough = scanned >= min_sample
        display = suppression_for(MeasureKind.SKILL_RATE, scanned, min_sample=min_sample)
        owned = set(have)
        rows: list[SkillRateRow] = []
        if enough:
            grouped = SkillGrouper().group_skills(
                SkillGroupRequest(
                    tuple(SkillRate(skill, rate) for skill, _, rate in rate_rows), thresholds.theta_core, thresholds.theta_common
                )
            )
            assert isinstance(grouped, tuple)
            bands = {g.skill_id: g.band for g in grouped}
            shown = [(skill, rate) for skill, _, rate in rate_rows if bands[skill] is not SkillBand.RARE]
            shown.sort(key=lambda item: (-item[1], item[0]))
            for skill, rate in shown:
                stat = Stat(value=rate, kind=MeasureKind.SKILL_RATE, display=display, cell_id=cell_id)
                rows.append(SkillRateRow(skill=skill, rate=stat, group=bands[skill].value, have=skill in owned))
        else:
            # Không tập nào đủ ngưỡng: kỹ năng có nhắc, theo mã. Thứ tự không mang xếp hạng.
            # Không kỹ năng nào được nhắc thì liệt kê mọi mã của ô: web coi `rows` rỗng là response hỏng.
            mentioned = [row for row in rate_rows if row[1] > 0] or rate_rows
            for skill, _, _ in sorted(mentioned):
                stat = Stat(value=None, kind=MeasureKind.SKILL_RATE, display=display, cell_id=cell_id)
                rows.append(SkillRateRow(skill=skill, rate=stat, group=None, have=skill in owned))
        core = [r for r in rows if r.group == SkillBand.CORE.value]
        data = SkillRatesData(
            role=role,
            level=level,
            cell_id=cell_id,
            rows=rows,
            core_size=len(core) if enough else None,
            have_core=sum(r.have for r in core) if enough else None,
        )
        cell = CellMeta(
            n=chosen.n,
            fallback_label=choice.label,
            seniority_mix=dict(chosen.seniority_mix),
            n_by_measure={SKILL_COUNT: scanned},
            insufficient_by_measure={SKILL_COUNT: not enough},
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in rules.coverage_notes
            ],
            cells={cell_id: cell},
        )
        return Envelope[SkillRatesData](data=data, meta=meta)

    def newcomer_roles(self) -> Envelope[NewcomerRolesData]:
        levels = self._rules.level_groups.get(ENTRY)
        if not levels:
            raise RuntimeError(f"config/rules.toml thiếu nhóm cấp bậc {ENTRY!r} trong level_groups.")
        with self._db().connect() as conn:
            latest = _latest_readable(conn, ENTRY)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố được tính cho nhóm mới vào nghề.", snapshot_date=None)
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            totals = _national_cells(conn, day, ALL)
            entries = _national_cells(conn, day, ENTRY)
            sources = _sources(conn, day)

        min_sample = self._rules.min_sample
        cells: dict[str, CellMeta] = {}
        rows: list[NewcomerRoleRow] = []
        for role in self._rules.roles:
            # Vai trò không có hàng ở snapshot này (chưa có tin nào): 0 tin, n = 0.
            total_n, total_mix = totals.get(role, (0, {}))
            entry_n, entry_mix = entries.get(role, (0, {}))
            total_cell_id, entry_cell_id = f"{NATIONWIDE}.{role}", f"{NATIONWIDE}.{role}.{ENTRY}"
            cells[total_cell_id] = _cell_meta(total_n, total_mix)
            cells[entry_cell_id] = _cell_meta(entry_n, entry_mix)
            if entry_n > total_n:
                raise RuntimeError(
                    f"stat_cells của snapshot {day.isoformat()} sai: vai trò {role} có {entry_n} tin entry-level "
                    f"nhiều hơn {total_n} tin của vai trò."
                )
            display = suppression_for(MeasureKind.LEVEL_SHARE, total_n, min_sample=min_sample)
            value = None if display is DisplayState.NULL_DATA else entry_n / total_n
            share = Stat(value=value, kind=MeasureKind.LEVEL_SHARE, display=display, cell_id=total_cell_id)
            rows.append(
                NewcomerRoleRow(role=role, total_cell_id=total_cell_id, entry_cell_id=entry_cell_id, share=share)
            )
        # Thứ tự hiển thị do máy chủ quyết (#144): dòng có tỷ lệ trước, rồi số tin entry-level giảm dần, rồi mã.
        rows.sort(key=lambda r: (r.share.display is DisplayState.NULL_DATA, -cells[r.entry_cell_id].n, r.role))
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources))))
                for n in self._rules.coverage_notes
            ],
            cells=cells,
        )
        return Envelope[NewcomerRolesData](data=NewcomerRolesData(levels=list(levels), rows=rows), meta=meta)

    def market_overview(self) -> Envelope[MarketOverviewData]:
        rules = self._rules
        with self._db().connect() as conn:
            latest = _latest_readable(conn, ALL)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố để dựng toàn cảnh thị trường.", snapshot_date=None)
            day: date = latest.snapshot_id
            rows = _overview_rows(conn, day)
            sources = _sources(conn, day)
        national = {(r.role, r.seniority): r for r in rows if r.scope == NATIONWIDE and r.years == ANY}
        total = national.get((ALL, ALL))
        if total is None or total.n == 0:
            raise UnknownCell("Snapshot đã chọn không có tin nào để dựng toàn cảnh.", snapshot_date=day)
        entry = national.get((ALL, ENTRY))
        by_years = {r.years: r for r in rows if r.scope == NATIONWIDE and r.role == ALL and r.seniority == ALL}
        counts = OverviewCounts(
            total_n=total.n,
            total_mix=dict(total.seniority_mix),
            entry_n=entry.n if entry is not None else 0,
            roles={
                role: (national[(role, ALL)].n, dict(national[(role, ALL)].seniority_mix))
                for role in rules.roles
                if (role, ALL) in national
            },
            role_entry={role: national[(role, ENTRY)].n for role in rules.roles if (role, ENTRY) in national},
            places={
                r.scope: r.n
                for r in rows
                if r.role == ALL and r.seniority == ALL and r.years == ANY and r.scope != NATIONWIDE
            },
            role_places=_role_places(rows),
            years_upto={int(y): by_years[str(y)].n for y in rules.years_options if str(y) in by_years},
            # mọi ô mốc số năm của vn.all ghi cùng một số tin không ghi số năm (#280)
            years_unstated=next((r.years_unstated for y, r in by_years.items() if y != ANY), 0),
        )
        data, cells = build_market_overview(counts, rules)
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=self._thresholds(latest),
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in rules.coverage_notes
            ],
            cells=cells,
        )
        return Envelope[MarketOverviewData](data=data, meta=meta)

    def learning_path(self, *, role: str, level: str, have: Collection[str]) -> Envelope[LearningPathData]:
        path = self._path_for(role)
        entry_cell_id = f"{NATIONWIDE}.{role}.{ENTRY}"
        if path is None:
            return self._path_not_ready(role, level, have, entry_cell_id)
        rates = self.skill_rates(role=role, level=level)
        day = rates.meta.snapshot_date
        chosen_level = rates.data.cell_id.removeprefix(f"{NATIONWIDE}.{role}").removeprefix(".") or ALL
        with self._db().connect() as conn:
            entry = _national_cells(conn, day, ENTRY).get(role, (0, {}))
            raw_rates = {skill: rate for skill, _, rate in _skill_rate_rows(conn, day, role, chosen_level)}
        data = ready(
            role=role, level=level, have=have, path=path, rates=rates.data, raw_rates=raw_rates, entry_cell_id=entry_cell_id
        )
        if data is None:
            raise UnknownCell("Lộ trình của vai trò đã chọn chưa có số liệu ở cấp bậc này.", snapshot_date=day)
        notes = list(rates.meta.coverage_notes)
        # Ô entry có thể chính là ô đã chọn: giữ `CellMeta` của `skill-rates` (có cỡ mẫu theo kỹ năng).
        cells = {entry_cell_id: _cell_meta(*entry)} | rates.meta.cells
        meta = rates.meta.model_copy(update={"cells": cells, "coverage_notes": notes})
        return Envelope[LearningPathData](data=data, meta=meta)

    def _path_for(self, role: str) -> RolePath | None:
        """Lộ trình của `role`: có trong file nội dung là hiện (DEC-14, #371)."""
        return self._paths.get(role)

    def _path_not_ready(
        self, role: str, level: str, have: Collection[str], entry_cell_id: str
    ) -> Envelope[LearningPathData]:
        with self._db().connect() as conn:
            latest = _latest_with_skill_rates(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có tỷ lệ kỹ năng.", snapshot_date=None)
            day: date = latest.snapshot_id
            if role not in self._rules.roles:
                raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=day)
            entry = _national_cells(conn, day, ENTRY).get(role, (0, {}))
            sources = _sources(conn, day)
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=self._thresholds(latest),
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources))))
                for n in self._rules.coverage_notes
            ],
            cells={entry_cell_id: _cell_meta(*entry)},
        )
        data = not_ready(role=role, level=level, have=have, entry_cell_id=entry_cell_id)
        return Envelope[LearningPathData](data=data, meta=meta)

    def posting_check(
        self,
        *,
        role: str,
        level: str,
        have: Collection[str],
        skills: Collection[str],
        facts: PostingFacts,
    ) -> Envelope[PostingCheckData]:
        # `skill_rates` đã tự quay về ô mọi cấp (phép 2, `CellSelector`) kèm nhãn của nó: soi tin dùng đúng ô và nhãn đó, như hồ sơ kỹ năng.
        rates = self.skill_rates(role=role, level=level)  # UnknownCell (404) khi vai trò không có ô nào
        cell_id = rates.data.cell_id
        day = rates.meta.snapshot_date
        chosen_level = cell_id.removeprefix(f"{NATIONWIDE}.{role}").removeprefix(".") or ALL
        with self._db().connect() as conn:
            # Tỷ lệ mọi kỹ năng của cùng ô: kỹ năng dưới θ_common không có dòng trong `rates` nhưng vẫn có tỷ lệ thật (review #234).
            raw_rates = {skill: rate for skill, _, rate in _skill_rate_rows(conn, day, role, chosen_level)}
            histograms = _distribution_rows(conn, day, role, chosen_level) if _has_distributions(conn, day) else None
        match = build_match(
            rates.data, list(skills), have, dict(self._rules.posting_match_weights), self._rules.config_version, raw_rates
        )
        meta = rates.meta
        market = _MARKET_NOT_READY
        signs: MarketSignInputs | None = None
        fx = None  # #104: chưa có tỷ giá của snapshot
        usd_without_fx = facts.salary is not None and facts.salary.currency == "usd" and fx is None
        if histograms is not None and not usd_without_fx:
            sample = MarketSample(
                experience_years=histograms.get(MARKET_YEARS, {}),
                skill_count=histograms.get(SKILL_COUNT, {}),
                salary_vnd_month=histograms.get(MARKET_SALARY, {}),
            )
            min_sample = self._rules.min_sample
            cell = meta.cells[cell_id]
            scanned = cell.n_by_measure[SKILL_COUNT]
            n_by = {
                SKILL_COUNT: sum(sample.skill_count.values()),
                MARKET_YEARS: sum(sample.experience_years.values()),
                MARKET_SALARY: sum(sample.salary_vnd_month.values()),
            }
            if n_by[SKILL_COUNT] != scanned:
                raise RuntimeError(
                    f"stat_posting_distributions của snapshot {day.isoformat()} sai: ô {cell_id} có {n_by[SKILL_COUNT]} tin trong phân bố số "
                    f"kỹ năng, nhưng tỷ lệ kỹ năng ghi {scanned} tin đã quét."
                )
            cell = cell.model_copy(
                update={"n_by_measure": n_by, "insufficient_by_measure": {m: n < min_sample for m, n in n_by.items()}}
            )
            meta = meta.model_copy(update={"cells": {**meta.cells, cell_id: cell}})
            market = build_market(  # #125: cùng ô (và nhãn quay về) với `match`, cùng hàm với bản giả
                cell_id=cell_id,
                cell=cell,
                sample=sample,
                facts=facts,
                posting_skills=list(skills),
                snapshot_date=day,
                min_sample=min_sample,
                ci_below_n=self._rules.posting_ci_below_n,
                fx=fx,
                upto_factor=self._rules.salary.upto_factor,
            )
            signs = market_sign_inputs(
                sample, cell_id=cell_id, min_sample=min_sample, facts=facts, fx=fx, upto_factor=self._rules.salary.upto_factor
            )
        data = PostingCheckData(
            role=role,
            branch=facts.branch,
            level=level,
            cell_id=cell_id,
            has_profile=bool(have),
            match=match,
            market=market,
            warnings=build_warnings(  # #126: #244–#246; D1, D3 đọc số của cùng ô với `market` (#125)
                facts, level=level, match=match, level_groups=self._rules.level_groups, market=signs
            ),
        )
        return Envelope[PostingCheckData](data=data, meta=meta)

    def language_shares(self, *, role: str) -> Envelope[LanguageSharesData]:
        """Ngoại ngữ entry-level của một vai trò (#175): đọc `stat_language_shares` và `stat_cells` của snapshot đã công bố mới nhất có hàng
        ngoại ngữ. Không đọc bảng tin (AD-7); chia phần trăm ở `build_language_shares`."""
        with self._db().connect() as conn:
            latest = _latest_with_language_shares(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có số liệu ngoại ngữ.", snapshot_date=None)
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            counts = _language_rows(conn, day, role)
            entry = _national_cells(conn, day, ENTRY).get(role)
            sources = _sources(conn, day)
        if set(counts) != set(LANGUAGES):
            raise UnknownCell("Snapshot đã chọn không có số liệu ngoại ngữ cho vai trò đã chọn.", snapshot_date=day)
        if entry is None:
            raise RuntimeError(f"stat_cells của snapshot {day.isoformat()} thiếu ô entry của vai trò {role}.")
        scanned = {n_scanned for _, _, n_scanned in counts.values()}
        if len(scanned) != 1:
            raise RuntimeError(
                f"stat_language_shares của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned khác nhau giữa các ngôn ngữ."
            )
        n_scanned = scanned.pop()
        if n_scanned > entry[0]:
            raise RuntimeError(
                f"stat_language_shares của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned = {n_scanned} "
                f"lớn hơn {entry[0]} tin entry-level của ô."
            )
        data, cell = build_language_shares(
            role=role,
            cell_n=entry[0],
            seniority_mix=entry[1],
            scanned=n_scanned,
            counts={code: (required, plus) for code, (required, plus, _) in counts.items()},
            min_sample=self._rules.min_sample,
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in self._rules.coverage_notes
            ],
            cells={data.cell_id: cell},
        )
        return Envelope[LanguageSharesData](data=data, meta=meta)

    def skill_pairs(self, *, role: str, skill: str | None) -> Envelope[SkillPairsData]:
        """Cặp kỹ năng entry-level của một vai trò (#184): đọc `stat_skill_pairs` và `stat_cells` của CÙNG snapshot với `skill_rates`
        (`_latest_with_skill_rates`), để hai route không trộn hai snapshot. Không đọc bảng tin (AD-7); thứ tự, giới hạn và bộ lọc ở
        `build_skill_pairs`. Vai trò dưới ngưỡng không có hàng: `n_scanned` lấy từ `stat_skill_rates` của ô entry (cùng mẫu số).
        Snapshot chưa có hàng cặp nào mà có ô entry đủ mẫu là snapshot công bố trước migration 0017: 404 `unknown_cell`."""
        with self._db().connect() as conn:
            latest = _latest_with_skill_rates(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có cặp kỹ năng.", snapshot_date=None)
            day: date = latest.snapshot_id
            if not _has_skill_pairs(conn, day) and _entry_has_enough(conn, day, self._rules.min_sample):
                raise UnknownCell("Snapshot mới nhất chưa tính cặp kỹ năng.", snapshot_date=day)
            thresholds = self._thresholds(latest)
            rows = _pair_rows(conn, day, role)
            entry = _national_cells(conn, day, ENTRY).get(role)
            scanned_rows = _entry_scanned(conn, day, role)
            sources = _sources(conn, day)
        if entry is None:
            raise UnknownCell("Snapshot đã chọn không có ô entry cho vai trò đã chọn.", snapshot_date=day)
        scanned = {n_scanned for _, _, _, n_scanned in rows}
        if len(scanned) > 1:
            raise RuntimeError(f"stat_skill_pairs của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned khác nhau giữa các cặp.")
        if scanned and scanned != {scanned_rows}:
            raise RuntimeError(
                f"stat_skill_pairs của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned = {next(iter(scanned))} "
                f"khác {scanned_rows} của stat_skill_rates ở ô entry."
            )
        n_scanned = scanned_rows
        if n_scanned > entry[0]:
            raise RuntimeError(
                f"stat_skill_pairs của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned = {n_scanned} "
                f"lớn hơn {entry[0]} tin entry-level của ô."
            )
        data, cell = build_skill_pairs(
            role=role,
            cell_n=entry[0],
            seniority_mix=entry[1],
            scanned=n_scanned,
            pairs=[(a, b, n_both) for a, b, n_both, _ in rows],
            skill=skill,
            min_sample=self._rules.min_sample,
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in self._rules.coverage_notes
            ],
            cells={data.cell_id: cell},
        )
        return Envelope[SkillPairsData](data=data, meta=meta)

    def level_ladder(self, *, role: str) -> Envelope[LevelLadderData]:
        """Thang cấp bậc của một vai trò (#189, #190, US-A9 #118): số tin mỗi cấp từ `seniority_mix` của ô toàn quốc mọi cấp, và tỷ lệ kỹ
        năng của từng ô cấp thô từ `stat_skill_rates` và lương đăng tuyển của từng ô cấp từ `stat_posting_distributions` (#191, thước `salary`), đọc CÙNG snapshot với `skill_rates` (`_latest_with_skill_rates`) nên không trộn hai
        snapshot. Snapshot chưa có hàng phân bố nào (trước migration 0018) là 404 `unknown_cell`, không phải "0/30 tin ghi lương". Chỉ đọc `stat_*` (AD-7); trạng thái bước, thứ tự và giới hạn ở `build_level_ladder`."""
        rules = self._rules
        levels = ladder_levels(rules)
        with self._db().connect() as conn:
            latest = _latest_with_skill_rates(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có tỷ lệ kỹ năng.", snapshot_date=None)
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            if role not in rules.roles:
                raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=day)
            if not _has_distributions(conn, day):
                # Snapshot tính trước migration 0018: không biết lương, không được in "0/30 tin ghi lương" (giống `skill_pairs` trước 0017).
                raise UnknownCell("Snapshot mới nhất chưa tính phân bố lương.", snapshot_date=day)
            cell = _ladder_cell(conn, day, role)
            rows = _ladder_rates(conn, day, role, levels)
            salary = _ladder_salary(conn, day, role, levels)  # #191
            sources = _sources(conn, day)
        if cell is None:
            raise UnknownCell("Snapshot đã chọn không có ô mọi cấp cho vai trò đã chọn.", snapshot_date=day)
        rates: dict[str, dict[str, float]] = {}
        for level, skill, rate, _ in rows:
            rates.setdefault(level, {})[skill] = rate
        data, cells = build_level_ladder(
            role=role,
            levels=levels,
            n_total=cell[0],
            seniority_mix=cell[1],
            scanned=_ladder_scanned(rows, day, role),
            rates=rates,
            min_sample=rules.min_sample,
            salary=salary,
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in rules.coverage_notes
            ],
            cells=cells,
        )
        return Envelope[LevelLadderData](data=data, meta=meta)

    def skill_roles(self, *, skill: str) -> Envelope[SkillRolesData]:
        rules = self._rules
        levels = rules.level_groups.get(ENTRY)
        if not levels:
            raise RuntimeError(f"config/rules.toml thiếu nhóm cấp bậc {ENTRY!r} trong level_groups.")
        label = find_seed_skill(skill)
        if label is None:
            raise UnknownSkill("Kỹ năng đã chọn không có trong bộ từ vựng.")
        min_sample = rules.min_sample
        with self._db().connect() as conn:
            latest = _latest_with_skill_rates(conn)
            if latest is None:
                raise UnknownCell("Chưa có snapshot nào đã công bố có tỷ lệ kỹ năng.", snapshot_date=None)
            day: date = latest.snapshot_id
            thresholds = self._thresholds(latest)
            mentioned_n, scanned_by_role, rate_by_role, with_by_role = _skill_role_rows(conn, day, skill)
            if mentioned_n is None:
                raise UnknownCell("Snapshot đã chọn không có số liệu nào của kỹ năng đã chọn.", snapshot_date=day)
            entries = _national_cells(conn, day, ENTRY)
            sources = _sources(conn, day)
        if mentioned_n == 0:
            stray = sorted(role for role, n_with in with_by_role.items() if n_with > 0)
            if stray:
                raise RuntimeError(
                    f"stat_skill_rates của snapshot {day.isoformat()} sai: kỹ năng {skill} có n_with = 0 ở vai trò all "
                    f"và cấp all nhưng vai trò {', '.join(stray)} có n_with > 0 ở cấp entry."
                )

        cells: dict[str, CellMeta] = {}
        rows: list[SkillRoleRow] = []
        for role in rules.roles:
            n, mix = entries.get(role, (0, {}))
            scanned = scanned_by_role.get(role, 0)
            if scanned > n:
                raise RuntimeError(
                    f"stat_skill_rates của snapshot {day.isoformat()} sai: vai trò {role} có n_scanned = {scanned} "
                    f"lớn hơn {n} tin entry-level của ô."
                )
            cell_id = f"{NATIONWIDE}.{role}.{ENTRY}"
            display = suppression_for(MeasureKind.SKILL_RATE, scanned, min_sample=min_sample)
            value = None if display is DisplayState.NULL_DATA else rate_by_role.get(role, 0.0)
            cells[cell_id] = CellMeta(
                n=n,
                fallback_label=None,
                seniority_mix=mix,
                n_by_measure={SKILL_COUNT: scanned},
                insufficient_by_measure={SKILL_COUNT: scanned < min_sample},
            )
            share = Stat(value=value, kind=MeasureKind.SKILL_RATE, display=display, cell_id=cell_id)
            rows.append(SkillRoleRow(role=role, share=share))
        # Thứ tự như bản giả (#166): dòng có tỷ lệ trước (giảm dần rồi mã); dòng `null_data` sau, cỡ mẫu của phép đo
        # giảm dần rồi mã.
        rows.sort(
            key=lambda r: (
                r.share.display is DisplayState.NULL_DATA,
                -(r.share.value or 0.0),
                -cells[r.share.cell_id].n_by_measure[SKILL_COUNT] if r.share.display is DisplayState.NULL_DATA else 0,
                r.role,
            )
        )
        meta = Meta(
            snapshot_date=day,
            snapshot_status=SnapshotStatus(latest.status),
            sources=sources,
            sources_failed=list(latest.sources_failed),
            thresholds=thresholds,
            coverage_notes=[
                CoverageNote(code=n.code, text=n.text.replace("{n}", str(len(sources)))) for n in rules.coverage_notes
            ],
            cells=cells,
        )
        data = SkillRolesData(
            skill=SkillLabel(code=label.code, name_en=label.name_en, name_vi=label.name_vi),
            level=ENTRY,
            levels=list(levels),
            mentioned=mentioned_n > 0,
            rows=rows,
        )
        return Envelope[SkillRolesData](data=data, meta=meta)


def _latest_readable(conn: Connection, level: str, years: str = ANY) -> Any:
    has_shares = sa.exists().where(
        stat_city_shares.c.snapshot_id == snapshots.c.snapshot_id,
        stat_city_shares.c.seniority == level,
        stat_city_shares.c.years == years,
    )
    has_sources = sa.exists().where(stat_sources.c.snapshot_id == snapshots.c.snapshot_id)
    stmt = (
        sa.select(snapshots.c.snapshot_id, snapshots.c.status, snapshots.c.sources_failed, snapshots.c.theta_version)
        .where(snapshots.c.status.in_(READABLE), has_shares, has_sources)
        .order_by(snapshots.c.snapshot_id.desc())
        .limit(1)
    )
    return conn.execute(stmt).one_or_none()


def _shares(conn: Connection, day: date, role: str, level: str, years: str) -> dict[str, float]:
    t = stat_city_shares
    stmt = sa.select(t.c.city, t.c.share).where(
        t.c.snapshot_id == day, t.c.role == role, t.c.seniority == level, t.c.years == years
    )
    return {r.city: r.share for r in conn.execute(stmt)}


def _cells(
    conn: Connection, day: date, role: str, level: str, years: str
) -> dict[str, tuple[int, dict[str, int], int]]:
    t = stat_cells
    stmt = sa.select(t.c.scope, t.c.n, t.c.seniority_mix, t.c.years_unstated).where(
        t.c.snapshot_id == day, t.c.role == role, t.c.branch == ALL, t.c.seniority == level, t.c.years == years
    )
    return {r.scope: (r.n, dict(r.seniority_mix), r.years_unstated) for r in conn.execute(stmt)}


def _national_cells(conn: Connection, day: date, level: str) -> dict[str, tuple[int, dict[str, int]]]:
    """`n` và cơ cấu cấp bậc của ô toàn quốc mỗi vai trò ở cấp lọc `level`, mọi số năm (#145).

    Ô `entry` do `aggregate` ghi với `n` = Intern + Fresher + Junior; ở đây chỉ đọc, không cộng lại.
    """
    t = stat_cells
    stmt = sa.select(t.c.role, t.c.n, t.c.seniority_mix).where(
        t.c.snapshot_id == day,
        t.c.scope == NATIONWIDE,
        t.c.branch == ALL,
        t.c.seniority == level,
        t.c.years == ANY,
        t.c.role != ALL,
    )
    return {r.role: (r.n, dict(r.seniority_mix)) for r in conn.execute(stmt)}


def _overview_rows(conn: Connection, day: date) -> list[Any]:
    """Các ô mà toàn cảnh (#328) dùng, mọi ngành (`branch = all`): ô mọi số năm ở cấp `all` và `entry` của mọi vai trò
    và mọi nơi, cộng các ô mốc số năm của `vn.all`. Chỉ đọc `n`, không đếm lại."""
    t = stat_cells
    stmt = sa.select(t.c.role, t.c.scope, t.c.seniority, t.c.years, t.c.n, t.c.seniority_mix, t.c.years_unstated).where(
        t.c.snapshot_id == day,
        t.c.branch == ALL,
        sa.or_(
            sa.and_(t.c.years == ANY, t.c.seniority.in_((ALL, ENTRY))),
            sa.and_(t.c.role == ALL, t.c.seniority == ALL, t.c.scope == NATIONWIDE),
        ),
    )
    return list(conn.execute(stmt))


def _role_places(rows: list[Any]) -> dict[str, dict[str, int]]:
    places: dict[str, dict[str, int]] = {}
    for r in rows:
        if r.role != ALL and r.seniority == ALL and r.years == ANY and r.scope != NATIONWIDE:
            places.setdefault(r.role, {})[r.scope] = r.n
    return places


def _cell_meta(n: int, mix: dict[str, int]) -> CellMeta:
    return CellMeta(n=n, fallback_label=None, seniority_mix=mix, n_by_measure={}, insufficient_by_measure={})


def _sources(conn: Connection, day: date) -> list[str]:
    stmt = sa.select(stat_sources.c.source).where(stat_sources.c.snapshot_id == day).order_by(stat_sources.c.source)
    return list(conn.execute(stmt).scalars())


def _display_names(rules: RulesConfig) -> dict[str, str]:
    """Tên hiển thị của vai trò và cấp bậc cho nhãn của phép 2: nhãn của `[labels.*]`, nhóm cấp viết hoa chữ đầu."""
    names = {code: label for label, code in rules.role_codes.items()}
    names.update({code: label for label, code in rules.level_codes.items()})
    names.update({group: group.capitalize() for group in rules.level_groups})
    names[ALL] = "mọi cấp"
    return names


def _mid_and_above(rules: RulesConfig) -> tuple[str, ...]:
    """Cấp thô không thuộc nhóm nào và không phải `unknown`: Mid, Senior, Lead (FR-19)."""
    grouped = {level for members in rules.level_groups.values() for level in members}
    return tuple(code for code in rules.level_codes.values() if code not in grouped and code != UNKNOWN_LEVEL)


def _latest_with_skill_rates(conn: Connection) -> Any:
    has_rates = sa.exists().where(stat_skill_rates.c.snapshot_id == snapshots.c.snapshot_id)
    has_sources = sa.exists().where(stat_sources.c.snapshot_id == snapshots.c.snapshot_id)
    stmt = (
        sa.select(snapshots.c.snapshot_id, snapshots.c.status, snapshots.c.sources_failed, snapshots.c.theta_version)
        .where(snapshots.c.status.in_(READABLE), has_rates, has_sources)
        .order_by(snapshots.c.snapshot_id.desc())
        .limit(1)
    )
    return conn.execute(stmt).one_or_none()


def _latest_with_language_shares(conn: Connection) -> Any:
    has_rows = sa.exists().where(stat_language_shares.c.snapshot_id == snapshots.c.snapshot_id)
    has_sources = sa.exists().where(stat_sources.c.snapshot_id == snapshots.c.snapshot_id)
    stmt = (
        sa.select(snapshots.c.snapshot_id, snapshots.c.status, snapshots.c.sources_failed, snapshots.c.theta_version)
        .where(snapshots.c.status.in_(READABLE), has_rows, has_sources)
        .order_by(snapshots.c.snapshot_id.desc())
        .limit(1)
    )
    return conn.execute(stmt).one_or_none()


def _has_distributions(conn: Connection, day: date) -> bool:
    """Snapshot đã tính phân bố của ô (#125): có ít nhất một hàng `stat_posting_distributions` (ô nào cũng được)."""
    return conn.execute(sa.select(sa.exists().where(stat_posting_distributions.c.snapshot_id == day))).scalar_one()


def _distribution_rows(conn: Connection, day: date, role: str, level: str) -> dict[str, dict[float, int]]:
    """`{thước đo: {giá trị: số tin}}` của ô toàn quốc (nhánh `all`, mọi số năm) như `aggregate` đã ghi (#125). Chỉ đọc theo khóa."""
    t = stat_posting_distributions
    stmt = sa.select(t.c.measure, t.c.value, t.c.n).where(
        t.c.snapshot_id == day, t.c.role == role, t.c.branch == ALL, t.c.seniority == level, t.c.years == ANY, t.c.scope == NATIONWIDE
    )
    out: dict[str, dict[float, int]] = {}
    for r in conn.execute(stmt):
        out.setdefault(r.measure, {})[float(r.value)] = r.n
    return out


def _has_skill_pairs(conn: Connection, day: date) -> bool:
    """Snapshot có ít nhất một hàng `stat_skill_pairs` (vai trò nào cũng được)."""
    return conn.execute(sa.select(sa.exists().where(stat_skill_pairs.c.snapshot_id == day))).scalar_one()


def _entry_has_enough(conn: Connection, day: date, min_sample: int) -> bool:
    """Có ô entry toàn quốc nào của snapshot với `n_scanned >= min_sample` (khi đó `aggregate` mới đã phải ghi cặp cho vai trò đó)."""
    r = stat_skill_rates
    where = (
        r.c.snapshot_id == day, r.c.branch == ALL, r.c.seniority == ENTRY, r.c.years == ANY, r.c.scope == NATIONWIDE,
        r.c.n_scanned >= min_sample,
    )
    return conn.execute(sa.select(sa.exists().where(*where))).scalar_one()


def _pair_rows(conn: Connection, day: date, role: str) -> list[tuple[str, str, int, int]]:
    """`[(skill_a, skill_b, n_both, n_scanned)]` của vai trò, như `aggregate` đã ghi (thưa)."""
    t = stat_skill_pairs
    stmt = sa.select(t.c.skill_a, t.c.skill_b, t.c.n_both, t.c.n_scanned).where(t.c.snapshot_id == day, t.c.role == role)
    return [(r.skill_a, r.skill_b, r.n_both, r.n_scanned) for r in conn.execute(stmt)]


def _entry_scanned(conn: Connection, day: date, role: str) -> int:
    """`n_scanned` của `stat_skill_rates` ở ô entry toàn quốc của vai trò (mẫu số của cặp); 0 khi chưa có hàng. Mọi hàng của ô cùng giá trị
    (#101), nên đọc một hàng, không tính gộp."""
    r = stat_skill_rates
    stmt = (
        sa.select(r.c.n_scanned)
        .where(r.c.snapshot_id == day, r.c.role == role, r.c.branch == ALL, r.c.seniority == ENTRY, r.c.years == ANY, r.c.scope == NATIONWIDE)
        .limit(1)
    )
    return conn.execute(stmt).scalar_one_or_none() or 0


def _ladder_cell(conn: Connection, day: date, role: str) -> tuple[int, dict[str, int]] | None:
    """`(n, seniority_mix)` của ô toàn quốc mọi cấp (`seniority = all`, mọi số năm, nhánh `all`) của vai trò: nguồn số tin mỗi cấp (#189)."""
    t = stat_cells
    stmt = sa.select(t.c.n, t.c.seniority_mix).where(
        t.c.snapshot_id == day, t.c.role == role, t.c.scope == NATIONWIDE, t.c.branch == ALL, t.c.seniority == ALL, t.c.years == ANY
    )
    row = conn.execute(stmt).one_or_none()
    return None if row is None else (row.n, dict(row.seniority_mix))


def _ladder_rates(conn: Connection, day: date, role: str, levels: list[str]) -> list[tuple[str, str, float, int]]:
    """`[(cấp, kỹ năng, rate, n_scanned)]` của các ô cấp thô của vai trò (nhánh `all`, mọi số năm, toàn quốc), như `aggregate` đã ghi (#190)."""
    r = stat_skill_rates
    stmt = sa.select(r.c.seniority, r.c.skill, r.c.rate, r.c.n_scanned).where(
        r.c.snapshot_id == day,
        r.c.role == role,
        r.c.branch == ALL,
        r.c.years == ANY,
        r.c.scope == NATIONWIDE,
        r.c.seniority.in_(levels),
    )
    return [(row.seniority, row.skill, row.rate, row.n_scanned) for row in conn.execute(stmt)]


def _ladder_salary(conn: Connection, day: date, role: str, levels: list[str]) -> dict[str, dict[float, int]]:
    """`{cấp: {lương VND một tháng: số cụm}}` của các ô cấp thô của vai trò (thước `salary`, nhánh `all`, mọi số năm, toàn quốc), như `aggregate`
    đã ghi ở `stat_posting_distributions` (#191). Chỉ đọc theo khóa; phân vị tính ở `build_level_ladder` (AD-7). Cấp không có hàng là không tin nào ghi lương."""
    t = stat_posting_distributions
    stmt = sa.select(t.c.seniority, t.c.value, t.c.n).where(
        t.c.snapshot_id == day,
        t.c.role == role,
        t.c.branch == ALL,
        t.c.years == ANY,
        t.c.scope == NATIONWIDE,
        t.c.measure == MARKET_SALARY,
        t.c.seniority.in_(levels),
    )
    out: dict[str, dict[float, int]] = {}
    for row in conn.execute(stmt):
        out.setdefault(row.seniority, {})[float(row.value)] = row.n
    return out


def _ladder_scanned(rows: list[tuple[str, str, float, int]], day: date, role: str) -> dict[str, int]:
    """`n_scanned` của từng ô cấp từ các hàng đã đọc: mọi hàng của một ô cùng giá trị (#101); khác nhau là dữ liệu hỏng, không chọn ngầm một giá trị."""
    found: dict[str, set[int]] = {}
    for level, _, _, n_scanned in rows:
        found.setdefault(level, set()).add(n_scanned)
    for level, values in found.items():
        if len(values) > 1:
            raise RuntimeError(
                f"n_scanned không thống nhất ở ô {role}/{level} của snapshot {day.isoformat()}: "
                f"{', '.join(map(str, sorted(values)))} (mọi hàng của một ô phải cùng n_scanned, #101)."
            )
    return {level: next(iter(values)) for level, values in found.items()}


def _language_rows(conn: Connection, day: date, role: str) -> dict[str, tuple[int, int, int]]:
    """`{ngôn ngữ: (n_required, n_plus, n_scanned)}` của vai trò, như `aggregate` đã ghi."""
    t = stat_language_shares
    stmt = sa.select(t.c.language, t.c.n_required, t.c.n_plus, t.c.n_scanned).where(t.c.snapshot_id == day, t.c.role == role)
    return {r.language: (r.n_required, r.n_plus, r.n_scanned) for r in conn.execute(stmt)}


def _skill_cell_stats(conn: Connection, day: date, role: str) -> dict[str, CellStats]:
    """Mọi ô toàn quốc của một vai trò (nhánh `all`, số năm `any`): `n`, cơ cấu cấp và `n_scanned`, theo cấp lọc."""
    c, r = stat_cells, stat_skill_rates
    cells = sa.select(c.c.seniority, c.c.n, c.c.seniority_mix).where(
        c.c.snapshot_id == day, c.c.role == role, c.c.branch == ALL, c.c.years == ANY, c.c.scope == NATIONWIDE
    )
    # `n_scanned` ghi cùng giá trị ở mọi hàng của ô (#101): đọc giá trị đã ghi, không tính lại, và không chọn ngầm
    # một giá trị khi các hàng khác nhau (dữ liệu hỏng).
    scanned_stmt = (
        sa.select(r.c.seniority, r.c.n_scanned)
        .where(r.c.snapshot_id == day, r.c.role == role, r.c.branch == ALL, r.c.years == ANY, r.c.scope == NATIONWIDE)
        .distinct()
        .order_by(r.c.seniority, r.c.n_scanned)
    )
    scanned: dict[str, list[int]] = {}
    for row in conn.execute(scanned_stmt):
        scanned.setdefault(row.seniority, []).append(row.n_scanned)
    for seniority, values in scanned.items():
        if len(values) > 1:
            raise RuntimeError(
                f"n_scanned không thống nhất ở ô {role}/{seniority} của snapshot {day.isoformat()}: "
                f"{', '.join(map(str, values))} (mọi hàng của một ô phải cùng n_scanned, #101)."
            )
    return {
        row.seniority: CellStats(
            n=row.n, seniority_mix=dict(row.seniority_mix), sample_n=scanned[row.seniority][0] if row.seniority in scanned else 0
        )
        for row in conn.execute(cells)
    }


def _skill_rate_rows(conn: Connection, day: date, role: str, level: str) -> list[tuple[str, int, float]]:
    """`(kỹ năng, n_with, rate)` của một ô, như `aggregate` đã ghi."""
    r = stat_skill_rates
    stmt = sa.select(r.c.skill, r.c.n_with, r.c.rate).where(
        r.c.snapshot_id == day,
        r.c.role == role,
        r.c.branch == ALL,
        r.c.seniority == level,
        r.c.years == ANY,
        r.c.scope == NATIONWIDE,
    )
    return [(row.skill, row.n_with, row.rate) for row in conn.execute(stmt)]


def _skill_role_rows(
    conn: Connection, day: date, skill: str
) -> tuple[int | None, dict[str, int], dict[str, float], dict[str, int]]:
    """Hàng `stat_skill_rates` của một kỹ năng (#168): `(n_with của vai trò all × cấp all, n_scanned, rate và n_with theo vai trò)`.

    Một truy vấn theo khóa `(snapshot_id, skill)`, phạm vi `vn`, nhánh `all`, số năm `any`, cấp `entry` hoặc `all`. Hàng
    `role = all`, `seniority = all` là mọi tin của mọi vai trò và cấp: nguồn của `mentioned` (`None` khi kỹ năng không có
    hàng nào ở snapshot). `n_scanned` và `rate` theo vai trò lấy từ hàng cấp `entry`, như `aggregate` đã ghi.
    """
    r = stat_skill_rates
    stmt = sa.select(r.c.role, r.c.seniority, r.c.n_with, r.c.n_scanned, r.c.rate).where(
        r.c.snapshot_id == day,
        r.c.skill == skill,
        r.c.scope == NATIONWIDE,
        r.c.branch == ALL,
        r.c.years == ANY,
        r.c.seniority.in_((ENTRY, ALL)),
    )
    mentioned: int | None = None
    scanned: dict[str, int] = {}
    rates: dict[str, float] = {}
    with_: dict[str, int] = {}
    for row in conn.execute(stmt):
        if row.role == ALL and row.seniority == ALL:
            mentioned = row.n_with
        elif row.seniority == ENTRY and row.role != ALL:
            scanned[row.role] = row.n_scanned
            rates[row.role] = row.rate
            with_[row.role] = row.n_with
    return mentioned, scanned, rates, with_
