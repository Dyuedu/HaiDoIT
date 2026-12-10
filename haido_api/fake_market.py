"""Bản giả của `MarketReadModel`: đọc `fixtures/fake_market.json`.

`learning_path` (#212) đọc thêm `fixtures/fake_learning_path.json` (đồ thị và lời dẫn); tỷ lệ của
từng kỹ năng lấy từ `skill_rates` của `fake_market.json`, nên lộ trình và `/skill-rates` luôn khớp.

Fixture chỉ chứa số thô: `n` của từng ô, giá trị tỷ trọng/tỷ lệ, ngưỡng. Mọi trạng thái hiển
thị (`display`, `insufficient_by_measure`) do `suppression_for` tính từ `n` và
`thresholds.min_sample` của fixture; dưới ngưỡng thì bản giả tự ẩn giá trị.

`city-shares` có hai cấp bậc lọc cho mỗi vai trò: `all` và `entry` (#163); cấp khác là `unknown_cell`. Fixture đặt
`city_shares[vai trò][cấp]`. Mốc số năm (#280) chỉ có `any` ở các khóa đó, cộng khóa `"<cấp>.y<N>"` (bản giả có
`all` / `entry.y1`) mang thêm `years_unstated_cell_id`; mốc khác là `unknown_cell`.

`skill_roles` (#166) đọc `skill_roles[mã kỹ năng]`: `entry[vai trò]` = số tin entry-level của vai trò có nhắc kỹ năng, và
`mentions_all_levels` = số tin ở mọi cấp nhắc kỹ năng (`mentioned` là `mentions_all_levels > 0`, AC 4 của #113). Ô
`vn.<vai trò>.entry` trong `cells` cho `n` (số tin của ô) và `n_by_measure.skill_count` (số tin đã quét kỹ năng, mẫu số
của tỷ lệ); tỷ lệ là số nhắc chia `skill_count`. Mã kỹ năng không có trong mục đó là `unknown_cell`. Fixture lệch `config/rules.toml`
(thiếu hay thừa vai trò, thiếu ô entry) là lỗi khởi tạo `ValueError` nói rõ chỗ lệch, không phải `KeyError`.

`posting_check` (#230) dựng trên `skill_rates` của cùng ô (nên cùng ô, cùng nhãn quay về), rồi đưa qua `posting_match.build_match`.
`level=junior` của `backend` có ô riêng `vn.backend.junior` (32 tin, đủ mẫu); `intern` quay về `vn.backend`; `data_engineer` không ô nào đủ 30.
Cấp mà bản giả không có hàng nào (`unknown` của tin không ghi cấp, hay `mid` của `devops`) quay về ô mọi cấp của vai trò, có nhãn quay
về, như `intern`: tin đọc ở bước một luôn qua được bước hai (`skill_rates` vẫn 404 ở những cấp đó, như trước). Mục `market` (#125)
dùng cùng ô với `match`; phân bố của ô rải `n_by_measure` lên hình của `fixtures/fake_posting_market.json` rồi qua `build_market`.

Bản giả không chọn ô và không quay về (phép 2 của registry, #3/#17): fixture ánh xạ thẳng
tham số sang ô đã dùng, và `fallback_label` lấy nguyên văn.
"""

import json
from collections.abc import Collection
from datetime import date
from pathlib import Path
from typing import Any

from haido_api.city_detail import CityCell, build_city_detail
from haido_api.language_shares import build_language_shares, cell_id_for
from haido_api.learning_path import (
    apply_have,
    build_stages,
    foundation_targets,
    missing_codes,
    topics_of,
)
from haido_api.level_ladder import build_level_ladder, ladder_levels
from haido_api.level_ladder import role_cell_id as ladder_role_cell_id
from haido_api.market_overview import BIG_CITIES, OverviewCounts, build_market_overview
from haido_api.market_source import UnknownCell
from haido_api.posting_market_signs import market_sign_inputs
from haido_api.posting_match import MarketSample, build_market, build_match
from haido_api.posting_warnings import build_warnings
from haido_api.schemas.learning_path import (
    LearningPathData,
    PathStatus,
)
from haido_api.schemas.market import (
    SKILL_ROLES_LEVEL_GROUP,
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
    PostingFxRate,
)
from haido_api.skill_pairs import build_skill_pairs
from haido_api.skill_pairs import cell_id_for as pair_cell_id_for
from haido_core.config import ALL_LEVELS, load_rules
from haido_core.domain.display_policy import DisplayState, MeasureKind, suppression_for
from haido_core.domain.envelope import (
    CellMeta,
    CoverageNote,
    Envelope,
    Meta,
    SnapshotStatus,
    Stat,
    Thresholds,
    sample_n,
)
from haido_core.domain.languages import LANGUAGES
from haido_core.vocab.skills import find_seed_skill

FIXTURE = Path(__file__).parent / "fixtures" / "fake_market.json"
LEARNING_PATH_FIXTURE = Path(__file__).parent / "fixtures" / "fake_learning_path.json"
POSTING_MARKET_FIXTURE = Path(__file__).parent / "fixtures" / "fake_posting_market.json"


class FakeMarket:
    """Nguồn giả cho mọi phép. Đọc fixture một lần lúc khởi tạo."""

    def __init__(
        self,
        fixture: Path = FIXTURE,
        learning_path_fixture: Path = LEARNING_PATH_FIXTURE,
        posting_market_fixture: Path = POSTING_MARKET_FIXTURE,
    ) -> None:
        raw: dict[str, Any] = json.loads(fixture.read_text(encoding="utf-8"))
        snapshot = raw["snapshot"]
        self._snapshot_date = date.fromisoformat(snapshot["snapshot_date"])
        self._snapshot_status = SnapshotStatus(snapshot["snapshot_status"])
        self._sources: list[str] = snapshot["sources"]
        self._sources_failed: list[str] = snapshot["sources_failed"]
        self._thresholds = Thresholds.model_validate(snapshot["thresholds"])
        self._coverage_notes = [
            CoverageNote.model_validate(c) for c in snapshot["coverage_notes"]
        ]
        self._cells: dict[str, dict[str, Any]] = raw["cells"]
        # city_shares[vai trò][cấp bậc lọc]: bản giả chỉ có `all` và `entry` (#163); cấp khác là `unknown_cell`.
        self._city_shares: dict[str, dict[str, dict[str, Any]]] = raw["city_shares"]
        self._skill_rates: dict[str, dict[str, dict[str, Any]]] = raw["skill_rates"]
        self._newcomer_roles: dict[str, Any] = raw["newcomer_roles"]
        self._skill_roles: dict[str, dict[str, Any]] = raw["skill_roles"]
        # Ngoại ngữ (#175): language_shares[vai trò] = {scanned, english: {required, plus}, japanese: {...}}; ô entry là `vn.<vai trò>.entry`.
        self._language_shares: dict[str, dict[str, Any]] = raw["language_shares"]
        # Cặp kỹ năng (#184): skill_pairs[vai trò] = [{skills: [a, b] (a < b), count}]; mẫu số là n_by_measure.skill_count của ô `vn.<vai trò>.entry`.
        self._skill_pairs: dict[str, list[dict[str, Any]]] = raw["skill_pairs"]
        # Thang cấp bậc (#188): level_ladder[vai trò][cấp] = {n_scanned, n_with, salary_vnd_month (#191)}; số tin mỗi cấp là seniority_mix của ô `vn.<vai trò>`.
        self._level_ladder: dict[str, dict[str, dict[str, Any]]] = {k: v for k, v in raw["level_ladder"].items() if not k.startswith("_")}
        # Chi tiết thành phố (#180): city_detail[thành phố][cấp[.y<N>]] là số đếm thô của các ô; thành phố khác là `unknown_cell`.
        self._city_detail: dict[str, dict[str, list[dict[str, Any]]]] = {
            k: v for k, v in raw["city_detail"].items() if not k.startswith("_")
        }
        # Toàn cảnh (#327): số đếm bổ sung mà `cells` chưa có (Hà Nội/TP.HCM của vài vai trò, mốc số năm).
        self._overview: dict[str, Any] = raw["market_overview"]
        # Lộ trình học (#212): đồ thị, lời dẫn, tài nguyên. Tỷ lệ lấy từ `skill_rates` ở trên, không chép số.
        path_raw: dict[str, Any] = json.loads(
            learning_path_fixture.read_text(encoding="utf-8")
        )
        self._paths: dict[str, list[dict[str, Any]]] = {
            role: entry["skills"] for role, entry in path_raw["roles"].items()
        }
        self._topics = {role: topics_of(entry) for role, entry in path_raw["roles"].items()}
        rules = self._rules = load_rules()
        self._roles: tuple[str, ...] = tuple(rules.roles)
        self._posting_weights = dict(rules.posting_match_weights)
        self._config_version = rules.config_version
        self._ci_below_n = rules.posting_ci_below_n
        # #125: hình phân bố của mục market (giá trị → trọng số) và tỷ giá giả của snapshot giả.
        posting_raw: dict[str, Any] = json.loads(posting_market_fixture.read_text(encoding="utf-8"))
        self._posting_fx = PostingFxRate.model_validate(posting_raw["fx"])
        self._posting_shapes: dict[str, dict[float, int]] = {
            measure: {float(value): weight for value, weight in shape.items()} for measure, shape in posting_raw["shapes"].items()
        }
        self._role_labels = {code: label for label, code in rules.role_codes.items()}
        self._check_skill_roles()

    def version(self) -> str:
        """Fixture đọc một lần lúc khởi tạo, nên số không bao giờ đổi trong một tiến trình (#343)."""
        return "fake"

    def _check_skill_roles(self) -> None:
        """Fixture `skill_roles` phải đủ và chỉ đủ vai trò của `config/rules.toml`, mỗi vai trò có ô entry (#166).

        Lệch là lỗi khởi tạo nói rõ chỗ lệch, để đổi config mà quên fixture không thành `KeyError` ở một request.
        """
        roles = set(self._roles)
        missing_cells = sorted(
            f"vn.{role}.{SKILL_ROLES_LEVEL_GROUP}"
            for role in roles
            if f"vn.{role}.{SKILL_ROLES_LEVEL_GROUP}" not in self._cells
        )
        if missing_cells:
            raise ValueError(
                f"fake_market.json: thiếu ô entry cho vai trò của config/rules.toml: {', '.join(missing_cells)}."
            )
        for skill, entry in self._skill_roles.items():
            counts = entry.get("entry", {})
            missing, extra = sorted(roles - set(counts)), sorted(set(counts) - roles)
            if missing or extra or "mentions_all_levels" not in entry:
                raise ValueError(
                    f"fake_market.json: skill_roles[{skill}] lệch config/rules.toml: thiếu vai trò {missing}, "
                    f"thừa vai trò {extra}, cần có mentions_all_levels."
                )

    def city_shares(self, *, role: str, level: str = "all", years: str = "any") -> Envelope[CitySharesData]:
        key = level if years == "any" else f"{level}.y{years}"
        entry = self._city_shares.get(role, {}).get(key)
        if entry is None:
            raise UnknownCell(
                "Không có ô thống kê nào cho vai trò, cấp bậc và số năm đã chọn.",
                snapshot_date=self._snapshot_date,
            )
        rows = [
            CityShareRow(
                city=row["city"],
                share=self._stat(
                    row["share"], MeasureKind.COMPOSITION_SHARE, row["cell_id"]
                ),
            )
            for row in entry["rows"]
        ]
        data = CitySharesData(
            role=role,
            level=level,
            years=years,
            years_unstated_cell_id=None if years == "any" else entry["years_unstated_cell_id"],
            total_cell_id=entry["total_cell_id"],
            rows=rows,
        )
        cell_ids = [entry["total_cell_id"], *(row["cell_id"] for row in entry["rows"])]
        if data.years_unstated_cell_id is not None:
            cell_ids.append(data.years_unstated_cell_id)
        return Envelope[CitySharesData](data=data, meta=self._meta(cell_ids, {}))

    def city_detail(
        self, *, city: str, level: str, years: str, role: str | None
    ) -> Envelope[CityDetailData]:
        key = level if years == "any" else f"{level}.y{years}"
        listed = self._city_detail.get(city, {}).get(key)
        if listed is None:
            raise UnknownCell(
                "Không có ô thống kê nào cho thành phố, cấp bậc và số năm đã chọn.", snapshot_date=self._snapshot_date
            )
        cells = {
            (c["seniority"], c["role"]): CityCell(
                n=c["n"], seniority_mix=c["seniority_mix"], work=None if c["work_model"] is None else tuple(c["work_model"])
            )
            for c in listed
        }
        data, metas = build_city_detail(
            city=city, level=level, years=years, role=role, roles=self._roles, cells=cells,
            min_sample=self._thresholds.min_sample, snapshot_date=self._snapshot_date,
        )
        meta = self._meta([], {}).model_copy(update={"cells": metas})
        return Envelope[CityDetailData](data=data, meta=meta)

    def skill_rates(
        self, *, role: str, level: str, have: Collection[str] = ()
    ) -> Envelope[SkillRatesData]:
        entry = self._skill_rates.get(role, {}).get(level)
        if entry is None:
            raise UnknownCell(
                "Không có ô thống kê nào cho vai trò và cấp bậc đã chọn.",
                snapshot_date=self._snapshot_date,
            )
        cell_id: str = entry["cell_id"]
        owned = set(have)
        rows = []
        for row in entry["rows"]:
            rate = self._stat(row["rate"], MeasureKind.SKILL_RATE, cell_id)
            group = None if rate.display is DisplayState.NULL_DATA else row["group"]
            rows.append(
                SkillRateRow(skill=row["skill"], rate=rate, group=group, have=row["skill"] in owned)
            )
        # Thứ tự hiển thị do máy chủ quyết (#149): dòng có tỷ lệ trước, tỷ lệ giảm dần, rồi mã. Bản thật theo cùng quy tắc.
        rows.sort(key=lambda r: (r.rate.value is None, -(r.rate.value or 0.0), r.skill))
        core = [r for r in rows if r.group == "core"]
        shown = any(r.rate.value is not None for r in rows)
        data = SkillRatesData(
            role=role,
            level=level,
            cell_id=cell_id,
            rows=rows,
            core_size=len(core) if shown else None,
            have_core=sum(r.have for r in core) if shown else None,
        )
        meta = self._meta([cell_id], {cell_id: entry["fallback_label"]})
        return Envelope[SkillRatesData](data=data, meta=meta)

    def newcomer_roles(self) -> Envelope[NewcomerRolesData]:
        rows = [
            NewcomerRoleRow(
                role=row["role"],
                total_cell_id=row["total_cell_id"],
                entry_cell_id=row["entry_cell_id"],
                share=self._stat(
                    row["share"], MeasureKind.LEVEL_SHARE, row["total_cell_id"]
                ),
            )
            for row in self._newcomer_roles["rows"]
        ]
        # Thứ tự hiển thị do máy chủ quyết: dòng có tỷ lệ trước, rồi số tin entry-level giảm dần,
        # rồi mã vai trò. Bản thật (#146) theo cùng quy tắc.
        rows.sort(
            key=lambda r: (
                r.share.display is DisplayState.NULL_DATA,
                -self._cells[r.entry_cell_id]["n"],
                r.role,
            )
        )
        data = NewcomerRolesData(levels=self._newcomer_roles["levels"], rows=rows)
        cell_ids = [cid for r in rows for cid in (r.total_cell_id, r.entry_cell_id)]
        return Envelope[NewcomerRolesData](data=data, meta=self._meta(cell_ids, {}))

    def market_overview(self) -> Envelope[MarketOverviewData]:
        cells = self._cells
        extra = self._overview
        role_places: dict[str, dict[str, int]] = {}
        for role in self._roles:
            found = {city: cells[f"{city}.{role}"]["n"] for city in BIG_CITIES if f"{city}.{role}" in cells}
            role_places[role] = found if len(found) == len(BIG_CITIES) else dict(extra["role_places"][role])
        counts = OverviewCounts(
            total_n=cells["vn.all"]["n"],
            total_mix=cells["vn.all"]["seniority_mix"],
            entry_n=cells["vn.all.entry"]["n"],
            roles={r: (cells[f"vn.{r}"]["n"], cells[f"vn.{r}"]["seniority_mix"]) for r in self._roles},
            role_entry={r: cells[f"vn.{r}.entry"]["n"] for r in self._roles if f"vn.{r}.entry" in cells},
            places={
                cid.split(".")[0]: cell["n"]
                for cid, cell in cells.items()
                if cid.endswith(".all") and not cid.startswith("vn.")
            },
            role_places=role_places,
            years_upto={int(k): v for k, v in extra["years_upto"].items()},
            years_unstated=extra["years_unstated"],
        )
        data, overview_cells = build_market_overview(counts, load_rules())
        meta = Meta(
            snapshot_date=self._snapshot_date,
            snapshot_status=self._snapshot_status,
            sources=self._sources,
            sources_failed=self._sources_failed,
            thresholds=self._thresholds,
            coverage_notes=self._coverage_notes,
            cells=overview_cells,
        )
        return Envelope[MarketOverviewData](data=data, meta=meta)

    def learning_path(
        self, *, role: str, level: str, have: Collection[str]
    ) -> Envelope[LearningPathData]:
        if role not in self._roles:
            raise UnknownCell(
                "Không có ô thống kê nào cho vai trò đã chọn.",
                snapshot_date=self._snapshot_date,
            )
        entry_cell_id = f"vn.{role}.entry"
        if role not in self._paths:
            empty = LearningPathData(
                role=role, level=level, status=PathStatus.NOT_READY, cell_id=None,
                entry_cell_id=entry_cell_id, stages=[], current_stage=None,
                have_on_path=0, path_size=0, have_ignored=sorted(set(have)), not_on_path=[],
            )  # fmt: skip
            return Envelope[LearningPathData](
                data=empty, meta=self._meta([entry_cell_id], {})
            )

        rates = self._skill_rates.get(role, {}).get(level)
        no_cell = UnknownCell(
            "Không có ô thống kê nào cho vai trò và cấp bậc đã chọn.",
            snapshot_date=self._snapshot_date,
        )
        if rates is None:
            raise no_cell
        cell_id: str = rates["cell_id"]
        by_skill = {row["skill"]: row for row in rates["rows"]}
        nodes = {node["skill"]: node for node in self._paths[role]}
        # Bản giả chỉ ném `UnknownCell` với yêu cầu hợp lệ: ô tỷ lệ không phủ hết nút của lộ trình thì không có lộ trình
        # cho (vai trò, cấp) này, thay vì để `KeyError` thành 500.
        if not set(nodes) <= set(by_skill):
            raise no_cell
        stats = {
            code: self._stat(by_skill[code]["rate"], MeasureKind.SKILL_RATE, cell_id)
            for code in nodes
        }
        groups = {
            code: None
            if stats[code].display is DisplayState.NULL_DATA
            else by_skill[code]["group"]
            for code in nodes
        }
        requires = {code: node["requires"] for code, node in nodes.items()}
        targets = foundation_targets(requires, groups)
        if any(
            groups[c] == "company_specific" and not (nodes[c]["foundation"] and targets[c])
            for c in nodes
        ):
            raise no_cell  # riêng công ty mà không phải nền tảng không được vào lộ trình (FR-20)
        stages = build_stages(self._topics[role], nodes, stats, groups)
        out, current, have_on_path, path_size, ignored = apply_have(stages, set(have))
        data = LearningPathData(
            role=role, level=level, status=PathStatus.READY, cell_id=cell_id,
            entry_cell_id=entry_cell_id, stages=out, current_stage=current,
            have_on_path=have_on_path, path_size=path_size, have_ignored=ignored,
            not_on_path=missing_codes(
                (
                    (r["skill"], None if stat.display is DisplayState.NULL_DATA else r["group"], stat.value)
                    for r in rates["rows"]
                    if (stat := self._stat(r["rate"], MeasureKind.SKILL_RATE, cell_id))
                ),
                {*nodes, *have},
            ),
        )  # fmt: skip
        cells = list(dict.fromkeys([cell_id, entry_cell_id]))
        meta = self._meta(cells, {cell_id: rates["fallback_label"]})
        return Envelope[LearningPathData](data=data, meta=meta)

    def language_shares(self, *, role: str) -> Envelope[LanguageSharesData]:
        raw = self._language_shares.get(role)
        cell = self._cells.get(cell_id_for(role))
        if raw is None or cell is None:
            raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=self._snapshot_date)
        data, cell_meta = build_language_shares(
            role=role,
            cell_n=cell["n"],
            seniority_mix=cell["seniority_mix"],
            scanned=raw["scanned"],
            counts={code: (raw[code]["required"], raw[code]["plus"]) for code in LANGUAGES},
            min_sample=self._thresholds.min_sample,
        )
        meta = self._meta([], {}).model_copy(update={"cells": {data.cell_id: cell_meta}})
        return Envelope[LanguageSharesData](data=data, meta=meta)

    def skill_pairs(self, *, role: str, skill: str | None) -> Envelope[SkillPairsData]:
        raw = self._skill_pairs.get(role)
        cell = self._cells.get(pair_cell_id_for(role))
        if raw is None or cell is None:
            raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=self._snapshot_date)
        data, cell_meta = build_skill_pairs(
            role=role,
            cell_n=cell["n"],
            seniority_mix=cell["seniority_mix"],
            scanned=self._sample(pair_cell_id_for(role)),
            pairs=[(p["skills"][0], p["skills"][1], p["count"]) for p in raw],
            skill=skill,
            min_sample=self._thresholds.min_sample,
        )
        meta = self._meta([], {}).model_copy(update={"cells": {data.cell_id: cell_meta}})
        return Envelope[SkillPairsData](data=data, meta=meta)

    def level_ladder(self, *, role: str) -> Envelope[LevelLadderData]:
        cell = self._cells.get(ladder_role_cell_id(role))
        if cell is None:
            raise UnknownCell("Không có ô thống kê nào cho vai trò đã chọn.", snapshot_date=self._snapshot_date)
        stored = self._level_ladder.get(role, {})  # vai trò không có mục: chưa quét cấp nào (n_scanned = 0)
        data, cells = build_level_ladder(
            role=role,
            levels=ladder_levels(load_rules()),
            n_total=cell["n"],
            seniority_mix=cell["seniority_mix"],
            scanned={level: entry["n_scanned"] for level, entry in stored.items()},
            rates={level: {skill: n / entry["n_scanned"] for skill, n in entry["n_with"].items()} for level, entry in stored.items()},
            min_sample=self._thresholds.min_sample,
            salary={  # #191: phân bố lương đăng tuyển của từng ô cấp, `{giá trị VND một tháng: số cụm}`
                level: {float(value): n for value, n in entry.get("salary_vnd_month", {}).items()} for level, entry in stored.items()
            },
        )
        meta = self._meta([], {}).model_copy(update={"cells": cells})
        return Envelope[LevelLadderData](data=data, meta=meta)

    def skill_roles(self, *, skill: str) -> Envelope[SkillRolesData]:
        entry = self._skill_roles.get(skill)
        seed = find_seed_skill(skill)
        if entry is None or seed is None:
            raise UnknownCell(
                "Không có ô thống kê nào cho kỹ năng đã chọn.", snapshot_date=self._snapshot_date
            )
        counts: dict[str, int] = entry["entry"]
        group = SKILL_ROLES_LEVEL_GROUP
        rows = []
        for role in self._roles:
            cell_id = f"vn.{role}.{group}"
            scanned = self._sample(cell_id)
            share = self._stat(counts[role] / scanned if scanned else 0.0, MeasureKind.SKILL_RATE, cell_id)
            rows.append(SkillRoleRow(role=role, share=share))
        # Thứ tự hiển thị do máy chủ quyết (#166): dòng có tỷ lệ trước, tỷ lệ giảm dần rồi mã vai trò; dòng `null_data`
        # sau, cỡ mẫu của phép đo giảm dần rồi mã. Bản thật (#168) theo cùng quy tắc.
        rows.sort(
            key=lambda r: (
                r.share.display is DisplayState.NULL_DATA,
                -(r.share.value or 0.0),
                -self._sample(r.share.cell_id) if r.share.value is None else 0,
                r.role,
            )
        )
        data = SkillRolesData(
            skill=SkillLabel(code=seed.code, name_en=seed.name_en, name_vi=seed.name_vi),
            level=group,
            levels=list(load_rules().level_groups[group]),
            mentioned=entry["mentions_all_levels"] > 0,  # mọi cấp, không chỉ entry-level (AC 4 của #113)
            rows=rows,
        )
        return Envelope[SkillRolesData](data=data, meta=self._meta([r.share.cell_id for r in rows], {}))

    def posting_check(
        self,
        *,
        role: str,
        level: str,
        have: Collection[str],
        skills: Collection[str],
        facts: PostingFacts,
    ) -> Envelope[PostingCheckData]:
        rates = self._posting_rates(role, level)  # UnknownCell khi vai trò không có ô nào; cờ have do build_match đặt
        match = build_match(rates.data, list(skills), have, self._posting_weights, self._config_version)
        data = PostingCheckData(
            role=role,
            branch=facts.branch,
            level=level,
            cell_id=rates.data.cell_id,
            has_profile=bool(have),
            match=match,
            market=build_market(  # #125: cùng ô (và nhãn quay về) với `match`
                cell_id=rates.data.cell_id,
                cell=rates.meta.cells[rates.data.cell_id],
                sample=self._posting_sample(rates.data.cell_id),
                facts=facts,
                posting_skills=list(skills),
                snapshot_date=self._snapshot_date,
                min_sample=self._thresholds.min_sample,
                ci_below_n=self._ci_below_n,
                fx=self._posting_fx,
                upto_factor=self._rules.salary.upto_factor,
            ),
            warnings=build_warnings(  # #126: #244–#246; D1, D3 đọc số của cùng ô với `market` (#125)
                facts,
                level=level,
                match=match,
                level_groups=self._rules.level_groups,
                market=market_sign_inputs(
                    self._posting_sample(rates.data.cell_id),
                    cell_id=rates.data.cell_id,
                    min_sample=self._thresholds.min_sample,
                    facts=facts,
                    fx=self._posting_fx,
                    upto_factor=self._rules.salary.upto_factor,
                ),
            ),
        )
        return Envelope[PostingCheckData](data=data, meta=rates.meta)

    def _posting_sample(self, cell_id: str) -> MarketSample:
        """Phân bố giả của ô cho #125: rải `n_by_measure` của ô lên hình của fixture bằng phần dư lớn nhất (hòa thì giá trị nhỏ trước),
        nên tổng luôn bằng X của "X/30" và cùng ô luôn ra cùng phân bố."""
        by = self._cells[cell_id]["n_by_measure"]

        def spread(measure: str, shape: dict[float, int]) -> dict[float, int]:
            n, total = by.get(measure, 0), sum(shape.values())
            exact = {v: n * w / total for v, w in shape.items()}
            out = {v: int(x) for v, x in exact.items()}
            for v in sorted(exact, key=lambda v: (-(exact[v] - out[v]), v))[: n - sum(out.values())]:
                out[v] += 1
            return out

        shapes = self._posting_shapes
        return MarketSample(
            experience_years=spread("experience_years", shapes["experience_years"]),
            skill_count=spread("skill_count", shapes["skill_count"]),
            salary_vnd_month=spread("salary", shapes["salary_vnd_month"]),
        )

    def _posting_rates(self, role: str, level: str) -> Envelope[SkillRatesData]:
        """Tỷ lệ kỹ năng của ô cho tin dán. Cấp không có ô (kể cả `unknown`) quay về ô mọi cấp của vai trò (phép 2) kèm nhãn."""
        try:
            return self.skill_rates(role=role, level=level)
        except UnknownCell:
            if level == ALL_LEVELS:
                raise
        rates = self.skill_rates(role=role, level=ALL_LEVELS)  # UnknownCell khi vai trò không có ô nào
        cell_id = rates.data.cell_id
        label = (
            f"Chưa có số riêng cho {self._role_labels.get(role, role)} ở cấp bậc này (tin không ghi cấp bậc, hoặc cấp chưa có ô), "
            f"nên số dưới đây lấy từ {self._role_labels.get(role, role)} ở mọi cấp bậc ({self._cells[cell_id]['n']} tin)."
        )
        cell = rates.meta.cells[cell_id].model_copy(update={"fallback_label": label})
        return Envelope[SkillRatesData](data=rates.data, meta=rates.meta.model_copy(update={"cells": {cell_id: cell}}))

    def _sample(self, cell_id: str) -> int:
        """Cỡ mẫu của tỷ lệ kỹ năng của ô: `n_by_measure.skill_count`, thiếu thì `n`."""
        cell = self._cells[cell_id]
        return sample_n(MeasureKind.SKILL_RATE, cell["n"], cell["n_by_measure"])

    def _stat(self, value: float | None, kind: MeasureKind, cell_id: str) -> Stat:
        cell = self._cells[cell_id]
        display = suppression_for(
            kind, sample_n(kind, cell["n"], cell["n_by_measure"]), min_sample=self._thresholds.min_sample
        )
        return Stat(
            value=None if display is DisplayState.NULL_DATA else value,
            kind=kind,
            display=display,
            cell_id=cell_id,
        )

    def _meta(
        self, cell_ids: list[str], fallback_labels: dict[str, str | None]
    ) -> Meta:
        return Meta(
            snapshot_date=self._snapshot_date,
            snapshot_status=self._snapshot_status,
            sources=self._sources,
            sources_failed=self._sources_failed,
            thresholds=self._thresholds,
            coverage_notes=self._coverage_notes,
            cells={
                cid: self._cell_meta(cid, fallback_labels.get(cid)) for cid in cell_ids
            },
        )

    def _cell_meta(self, cell_id: str, fallback_label: str | None) -> CellMeta:
        cell = self._cells[cell_id]
        n_by_measure: dict[str, int] = cell["n_by_measure"]
        # Ba thước đo của mục ô (số kỹ năng, số năm, lương) đều là phân vị (FR-30).
        insufficient = {
            measure: suppression_for(
                MeasureKind.PERCENTILE, n, min_sample=self._thresholds.min_sample
            )
            is DisplayState.NULL_DATA
            for measure, n in n_by_measure.items()
        }
        return CellMeta(
            n=cell["n"],
            fallback_label=fallback_label,
            seniority_mix=cell["seniority_mix"],
            n_by_measure=n_by_measure,
            insufficient_by_measure=insufficient,
        )
