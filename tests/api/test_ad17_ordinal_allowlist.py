"""AD-17, AD-22 — danh sách trường được dấu `Ordinal` (số thứ tự và số đếm của response, #212).

Thêm một trường `Ordinal` mới là mở thêm một lỗ trong luật "mọi số là Stat". Test này khóa tập đó: thêm trường thì phải
sửa danh sách ở đây và giải thích trong `docs/api/envelope-meta.md`.
"""

import types
from typing import Annotated, Union, get_args, get_origin

from pydantic import BaseModel

from haido_api.routes import market, roles, skills
from haido_core.domain.envelope import OrdinalRef

ALLOWED = {
    "PathStage.stage",
    "LearningPathData.current_stage",
    "LearningPathData.have_on_path",
    "LearningPathData.path_size",
    # #149: "bạn có X trong Y kỹ năng core" của hồ sơ kỹ năng, đếm ở API (AD-22).
    "SkillRatesData.core_size",
    "SkillRatesData.have_core",
    # #230: điểm và số đếm của mức khớp tin dán, tính ở API (AD-22) trên mã kỹ năng của tin và hồ sơ.
    "PostingGroupCount.total",
    "PostingGroupCount.had",
    "PostingMatchLevel.points",
    "PostingMatchLevel.max_points",
    "PostingMatchLevel.percent",
    # #230 (vòng review): thông tin của chính tin dán (không phải số liệu thị trường): tiền của tin đã quy đổi (VND một tháng, số
    # nguyên theo AD-17 "tiền là số nguyên VND/tháng"), tỷ giá của snapshot (VND một USD), số đếm của dữ kiện từng dấu hiệu.
    "PostingSalaryConversion.min_vnd_month",
    "PostingSalaryConversion.max_vnd_month",
    "PostingSalaryComparison.compared_vnd_month",
    "PostingFxRate.rate",
    "PostingCollectedCounts.repost_count",
    "PostingCollectedCounts.snapshots_seen",
    "WideSkillsFact.skill_count",
    "SpecificHeavyFact.recognised_count",
    "SpecificHeavyFact.specific_count",
    "HighReqLowPayFact.skill_count",
    "HighReqLowPayFact.salary_ceiling_vnd_month",
    "HighReqLowPayFact.compared_vnd_month",
    "RepostedFact.reposts",
    "RepostedFact.snapshots_seen",
    "FeeFirstFact.quote_count",
    # #175: số cụm của từng mức ngoại ngữ (bắt buộc, điểm cộng, không nhắc) và số cụm đã quét (mẫu số); cùng số có ở
    # `meta.cells[...].n_by_measure.language_scanned`, và `Envelope` kiểm `data.n` khớp nó.
    "LanguageBucket.count",
    "LanguageSharesData.n",
    "SkillPair.count",  # #184: số cụm có cả hai kỹ năng; `share` là Stat pair_share
    "SkillPairsData.n",  # #184: số cụm đã quét kỹ năng, bằng `meta.cells[...].n_by_measure.skill_count`
    "SkillPairsData.n_entry",  # #184: số tin entry của vai trò, bằng `meta.cells[...].n`
    "LadderLevel.count",  # #188: số tin của vai trò ở một cấp (seniority_mix), bằng `meta.cells[...].n`; không bị ẩn dưới ngưỡng
    "LadderLevel.n_scanned",  # #188: số tin đã quét kỹ năng của cấp, bằng `meta.cells[...].n_by_measure.skill_count`
    "LadderPay.n_stated",  # #191: số tin ghi lương của cấp (X của "X/30"), bằng `meta.cells[...].n_by_measure.salary`; không bị ẩn dưới ngưỡng
    "LevelLadderData.n_total",  # #188: số tin của vai trò ở mọi cấp, bằng `meta.cells[...].n`
    "LanguageSharesData.n_entry",  # đợt review fixes 2026-12-07: số tin entry của vai trò, bằng `meta.cells[...].n`
    # #389: tóm tắt đầu kết quả Soi tin, chép số đếm của chính response (`match.groups[core]`, số dấu hiệu `triggered`).
    "PostingSummary.core_had",
    "PostingSummary.core_total",
    "PostingSummary.signs_triggered",
}


def _carries_ordinal(annotation: object) -> bool:
    if isinstance(annotation, OrdinalRef):
        return True
    return any(_carries_ordinal(arg) for arg in get_args(annotation))


def _models_in(annotation: object) -> list[type[BaseModel]]:
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return [annotation]
    origin = get_origin(annotation)
    if origin is Annotated or origin in (Union, types.UnionType) or origin is not None:
        return [m for arg in get_args(annotation) for m in _models_in(arg)]
    return []


def _collect(
    model: type[BaseModel], seen: set[type[BaseModel]], found: set[str]
) -> None:
    if model in seen:
        return
    seen.add(model)
    for name, info in model.model_fields.items():
        if any(isinstance(m, OrdinalRef) for m in info.metadata) or _carries_ordinal(
            info.annotation
        ):
            found.add(f"{model.__name__}.{name}")
        for inner in _models_in(info.annotation):
            _collect(inner, seen, found)


def test_ad17_chi_nhung_truong_trong_danh_sach_mang_dau_ordinal() -> None:
    found: set[str] = set()
    seen: set[type[BaseModel]] = set()
    checked = 0
    for route in [*market.router.routes, *skills.router.routes, *roles.router.routes]:
        model = getattr(route, "response_model", None)
        if not (isinstance(model, type) and issubclass(model, BaseModel)):
            continue
        checked += 1
        _collect(model, seen, found)
    assert checked >= 4, "không tìm thấy route nào có response_model"
    assert found == ALLOWED, sorted(found ^ ALLOWED)
