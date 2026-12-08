"""Hình `data` của `GET /api/v1/learning-path` (#212). Envelope bọc ngoài nằm ở `haido_core.domain.envelope`.

Lộ trình đã xếp sẵn (AD-7). Mỗi chặng là một chủ đề có tên; chặng `choose_one` là các lựa chọn thay nhau. **Chặng là thuộc tính của từng nút kỹ năng**, không phụ thuộc `have`: lọc theo
`have` không đổi chặng hay thứ tự, chỉ đổi cờ `have` và các số đếm (AD-22). Khóa xếp trong một chặng theo FR-22:
(nhóm, tỷ lệ giảm dần, mã kỹ năng A–Z), do phép 8 (`order_path`) quyết định; không có khóa xếp thứ hai.
"""

from collections import Counter
from collections.abc import Sequence
from enum import StrEnum
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import CellId, Ordinal, Stat
from haido_core.domain.path_order import PathOrderer
from haido_core.domain.registry import PathRequest, SkillBand
from haido_core.domain.registry import PathSkill as RegistryPathSkill
from haido_core.domain.resource_url import url_key, url_problem
from haido_core.vocab.skills import is_skill_code, seed_version

_CONFIG = ConfigDict(
    extra="forbid", use_attribute_docstrings=True, revalidate_instances="always"
)
_BAND_OF_GROUP: dict[str | None, SkillBand] = {
    "core": SkillBand.CORE,
    "common": SkillBand.COMMON,
    "company_specific": SkillBand.RARE,
    None: SkillBand.RARE,
}

SkillCode = Annotated[str, Field(max_length=40)]


class PathStatus(StrEnum):
    READY = "ready"
    """Vai trò có lộ trình trong file nội dung."""

    NOT_READY = "not_ready"
    """Chưa có lộ trình trong file nội dung: không có chặng; web gợi ý hồ sơ kỹ năng (`skill-rates`)."""


class ResourceKind(StrEnum):
    OVERVIEW = "overview"
    """Giới thiệu chung, định nghĩa (ví dụ Wikipedia)."""

    LEARN = "learn"
    """Tài liệu chính thức, hướng dẫn, khóa học, sách."""

    PRACTICE = "practice"
    """Bài tập, phòng thực hành, dự án."""


class ResourceCost(StrEnum):
    FREE = "free"
    """Đọc được nội dung mà không phải trả tiền (khóa cho dự thính miễn phí cũng tính)."""

    PAID = "paid"


_KIND_ORDER = {
    ResourceKind.OVERVIEW: 0,
    ResourceKind.LEARN: 1,
    ResourceKind.PRACTICE: 2,
}
MIN_RESOURCES, MAX_RESOURCES = 2, 5


class PathResource(BaseModel):
    """Một tài liệu của kỹ năng, có loại và chi phí (#121)."""

    model_config = _CONFIG

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    """Tên tài liệu."""

    url: str
    """Link `https://` không có dấu gạch ngược, `@`, khoảng trắng hay cổng; fragment được phép. Hai link của cùng một kỹ
    năng không được trùng sau khi chuẩn hóa (tên miền viết thường, bỏ `/` cuối, bỏ fragment, giữ query)."""

    kind: ResourceKind
    """`overview`, `learn` hoặc `practice`."""

    cost: ResourceCost
    """`free` hoặc `paid`; web ghi nhãn chữ "Miễn phí" hoặc "Trả phí"."""

    @model_validator(mode="after")
    def _link_https(self) -> Self:
        if (problem := url_problem(self.url)) is not None:
            raise ValueError(f"url phải là link https hợp lệ ({problem}).")
        return self


class PathSkill(BaseModel):
    """Một kỹ năng trên lộ trình."""

    model_config = _CONFIG

    skill: SkillCode
    """Mã kỹ năng, snake_case (#205), có trong bộ từ vựng."""

    rate: Stat
    """Tỷ lệ xuất hiện, `kind = skill_rate`, `cell_id = data.cell_id`. Khớp `skill-rates` cùng ô."""

    group: str | None
    """`core`, `common`, `company_specific`; `null` khi `rate` là `null_data` (như `SkillRateRow`)."""

    foundation_for: list[SkillCode]
    """Không rỗng khi đây là kỹ năng nền tảng (FR-20): mã các kỹ năng `core` hoặc `common` trên lộ trình mà nó là tổ
    tiên, bắc cầu qua `prerequisite_for` (cháu cũng tính), xếp A–Z. Mỗi mã đều đi tới được từ kỹ năng này qua
    `prerequisite_for`. Rỗng khi `group` bị ẩn (`null`): chưa biết nhóm của ai nên không ghi nền tảng.
    Web ghi "Kỹ năng nền tảng (cần cho X)"."""

    prerequisite_for: list[SkillCode]
    """Mã các kỹ năng trên lộ trình cần kỹ năng này trực tiếp (chỉ cạnh trực tiếp, không bắc cầu); luôn ở chặng sau."""

    have: bool
    """Đã có trong `?have=`."""

    blurb: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    """Lời dẫn viết sẵn: không chữ số ngoài tên công nghệ, không `%` (FR-23)."""

    resources: Annotated[
        list[PathResource], Field(min_length=MIN_RESOURCES, max_length=MAX_RESOURCES)
    ]
    """2 đến 5 tài liệu, xếp sẵn theo loại (`overview`, `learn`, `practice`), cùng loại thì miễn phí trước trả phí. Có ít
    nhất một `learn` miễn phí, tối đa một `overview`, URL không trùng. Web không sắp xếp lại (AD-22)."""

    @model_validator(mode="after")
    def _kiem_tung_ky_nang(self) -> Self:
        if not is_skill_code(self.skill):
            raise ValueError(f"Mã kỹ năng sai định dạng: {self.skill!r}.")
        if self.rate.kind is not MeasureKind.SKILL_RATE:
            raise ValueError(f"rate phải là skill_rate, nhận {self.rate.kind}.")
        hidden = self.rate.display is DisplayState.NULL_DATA
        if hidden and self.group is not None:
            raise ValueError("rate là null_data thì group phải là null.")
        if not hidden and self.group is None:
            raise ValueError("rate có giá trị thì group phải có.")
        _check_resource_list(self)
        if self.group == "company_specific" and not self.foundation_for:
            raise ValueError(
                f"{self.skill}: kỹ năng riêng công ty chỉ vào lộ trình khi là nền tảng (FR-20)."
            )
        return self


def _check_resource_list(skill: "PathSkill") -> None:
    items = skill.resources
    if not any(
        r.kind is ResourceKind.LEARN and r.cost is ResourceCost.FREE for r in items
    ):
        raise ValueError(f"{skill.skill}: phải có ít nhất một tài liệu learn miễn phí.")
    if sum(r.kind is ResourceKind.OVERVIEW for r in items) > 1:
        raise ValueError(f"{skill.skill}: tối đa một tài liệu overview.")
    if len({url_key(r.url) for r in items}) != len(items):
        raise ValueError(f"{skill.skill}: URL tài liệu trùng nhau.")
    keys = [(_KIND_ORDER[r.kind], r.cost is ResourceCost.PAID) for r in items]
    if keys != sorted(keys):
        raise ValueError(
            f"{skill.skill}: tài liệu phải xếp theo loại, cùng loại thì miễn phí trước."
        )


class PathStage(BaseModel):
    """Một chặng: một chủ đề và các kỹ năng của nó đã xếp thứ tự."""

    model_config = _CONFIG

    stage: Ordinal
    """Số chặng, từ 1, liền nhau."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    """Tên chủ đề, viết sẵn: không chữ số ngoài tên công nghệ, không `%` (FR-23)."""

    choose_one: bool
    """Các kỹ năng là lựa chọn thay nhau (ví dụ ngôn ngữ): chặng xong khi đã có một kỹ năng. Cần ít nhất hai kỹ năng.
    `prerequisite_for` của một kỹ năng ở đây là gợi ý cho người đã chọn nó, không khóa chặng sau."""

    skills: Annotated[list[PathSkill], Field(min_length=1)]
    """Theo khóa FR-22: nhóm (cốt lõi trước), tỷ lệ giảm dần, mã A–Z."""

    @model_validator(mode="after")
    def _chon_mot(self) -> Self:
        if self.choose_one and len(self.skills) < 2:
            raise ValueError(f"Chặng {self.stage} chọn một phải có ít nhất hai kỹ năng.")
        return self

    def is_done(self) -> bool:
        """Đã có đủ kỹ năng của chặng: một kỹ năng ở chặng chọn một, mọi kỹ năng ở chặng khác."""
        flags = [s.have for s in self.skills]
        return any(flags) if self.choose_one else all(flags)


def _reachable(direct: dict[str, list[str]], start: str) -> set[str]:
    """Mọi mã đi tới được từ `start` qua các cạnh trực tiếp (bắc cầu). Đồ thị đã được kiểm là tăng chặng."""
    seen: set[str] = set()
    todo = list(direct.get(start, ()))
    while todo:
        code = todo.pop()
        if code not in seen:
            seen.add(code)
            todo.extend(direct.get(code, ()))
    return seen


def band_of(group: str | None) -> SkillBand:
    """Nhóm của snapshot thành nhóm của phép 8: `core`, `common` giữ nguyên; `company_specific` và nhóm bị ẩn
    (`None`) là `rare`. Nhóm đã so với θ đóng băng của snapshot (#102) nên đổi θ là đổi nhóm, rồi đổi thứ tự."""
    return _BAND_OF_GROUP[group]


def path_skill_input(code: str, stage: int, group: str | None, rate: float | None) -> RegistryPathSkill:
    """Nút cho phép 8. Tỷ lệ bị ẩn (`None`) tính là 0."""
    return RegistryPathSkill(skill_id=code, stage=stage, band=band_of(group), rate=rate or 0.0)


def ordered_codes(skills: Sequence[PathSkill]) -> list[str]:
    """Thứ tự FR-22 của các kỹ năng trong cùng một chặng: gọi phép 8 (`order_path`), không có cạnh trong chặng."""
    inputs = tuple(path_skill_input(s.skill, 1, s.group, s.rate.value) for s in skills)
    request = PathRequest(gaps=tuple(s.skill_id for s in inputs), edges=(), skills=inputs)
    return list(PathOrderer().order_path(request))


class LearningPathData(BaseModel):
    """`data` của `GET /api/v1/learning-path`."""

    model_config = _CONFIG

    role: str
    """Vai trò đã chọn."""

    level: str
    """Cấp bậc đã chọn."""

    status: PathStatus
    """`ready` hoặc `not_ready`. `not_ready` là kết quả bình thường (200), không phải lỗi."""

    cell_id: CellId | None
    """Ô cho các tỷ lệ; khác `entry_cell_id` khi quay về ô rộng hơn (`meta.cells[cell_id].fallback_label`).
    `null` khi `not_ready`."""

    entry_cell_id: CellId
    """Ô entry-level của vai trò; `meta.cells[entry_cell_id].n` là số tin entry-level (#221), có cả khi quay về."""

    stages: list[PathStage]
    """Các chặng đã xếp. Rỗng khi `not_ready`."""

    current_stage: Ordinal | None
    """Chặng đầu tiên chưa xong (chặng chọn một xong khi có một kỹ năng); `null` khi mọi chặng đã xong hoặc `not_ready`."""

    have_on_path: Ordinal
    """Số kỹ năng trên lộ trình mà người dùng đã có ("N" của "N of M skills on this path")."""

    path_size: Ordinal
    """Số kỹ năng trên lộ trình ("M")."""

    have_ignored: list[SkillCode]
    """Mã hợp lệ trong `?have=` không có trên lộ trình này, xếp A–Z."""

    not_on_path: list[SkillCode]
    """Mã kỹ năng `core` hoặc `common` của ô đã dùng (`cell_id`, sau khi quay về) mà nội dung của vai trò không có nút
    và người dùng chưa có (`have`; ở luồng CV là kỹ năng đọc từ CV cộng `have`): core trước common, tỷ lệ giảm dần, rồi
    mã A–Z. Tính theo nội dung biên soạn của vai trò, không theo kế hoạch đã được mô hình tỉa. Rỗng khi nhóm bị ẩn (`null_data`) hoặc `not_ready`. Web hiện câu
    "các kỹ năng phổ biến ở cấp này chưa có trong lộ trình" kèm tên; không tự tính (AD-22)."""

    @model_validator(mode="after")
    def _trang_thai(self) -> Self:
        if self.status is PathStatus.NOT_READY:
            if self.stages:
                raise ValueError("not_ready thì không có chặng.")
            if self.cell_id is not None:
                raise ValueError("not_ready thì cell_id phải là null.")
            if self.not_on_path:
                raise ValueError("not_ready thì not_on_path phải rỗng.")
            if self.current_stage is not None or self.have_on_path or self.path_size:
                raise ValueError(
                    "not_ready thì current_stage là null, have_on_path và path_size là 0."
                )
        else:
            if not self.stages:
                raise ValueError("ready thì phải có chặng.")
            if self.cell_id is None:
                raise ValueError("ready thì cell_id phải có.")
        return self

    @model_validator(mode="after")
    def _chang_va_thu_tu(self) -> Self:
        numbers = [s.stage for s in self.stages]
        if numbers != list(range(1, len(numbers) + 1)):
            raise ValueError(f"Các stage phải đánh số liền từ 1, nhận {numbers}.")
        for st in self.stages:
            if [s.skill for s in st.skills] != ordered_codes(st.skills):
                raise ValueError(
                    f"Chặng {st.stage} sai thứ tự FR-22 (nhóm, tỷ lệ giảm dần, mã A–Z)."
                )
        for s in self._skills():
            if self.cell_id is not None and s.rate.cell_id != self.cell_id:
                raise ValueError(
                    f"rate của {s.skill} thuộc ô {s.rate.cell_id!r}, phải là cell_id {self.cell_id!r}."
                )
        return self

    @model_validator(mode="after")
    def _tham_chieu(self) -> Self:
        skills = self._skills()
        trung = sorted(
            code for code, k in Counter(s.skill for s in skills).items() if k > 1
        )
        if trung:
            raise ValueError(f"Mã kỹ năng lặp trên lộ trình: {', '.join(trung)}.")
        stage_of = {s.skill: st.stage for st in self.stages for s in st.skills}
        for st in self.stages:
            for s in st.skills:
                for field, codes in (
                    ("prerequisite_for", s.prerequisite_for),
                    ("foundation_for", s.foundation_for),
                ):
                    for code in codes:
                        if code not in stage_of:
                            raise ValueError(
                                f"{s.skill}.{field}: {code} không có trên lộ trình."
                            )
                        if stage_of[code] <= st.stage:
                            raise ValueError(
                                f"{s.skill} (chặng {st.stage}) phải ở chặng trước {code} (chặng {stage_of[code]})."
                            )
        direct = {s.skill: s.prerequisite_for for s in skills}
        group_of = {s.skill: s.group for s in skills}
        for s in skills:
            if not s.foundation_for:
                continue
            reach = _reachable(direct, s.skill)
            for code in s.foundation_for:
                if code not in reach:
                    raise ValueError(
                        f"{s.skill}: foundation_for {code} không đi tới được qua prerequisite_for."
                    )
                if group_of[code] not in ("core", "common"):
                    raise ValueError(
                        f"{s.skill}: foundation_for {code} phải thuộc nhóm core hoặc common."
                    )
        return self

    @model_validator(mode="after")
    def _dem(self) -> Self:
        skills = self._skills()
        have = sum(1 for s in skills if s.have)
        if self.path_size != len(skills):
            raise ValueError(f"path_size phải là {len(skills)}, nhận {self.path_size}.")
        if self.have_on_path != have:
            raise ValueError(f"have_on_path phải là {have}, nhận {self.have_on_path}.")
        want = next((st.stage for st in self.stages if not st.is_done()), None)
        if self.current_stage != want:
            raise ValueError(
                f"current_stage phải là {want}, nhận {self.current_stage}."
            )
        on_path = {s.skill for s in skills}
        if len(set(self.not_on_path)) != len(self.not_on_path):
            raise ValueError("not_on_path không được trùng mã.")
        listed = sorted(c for c in self.not_on_path if c in on_path)
        if listed:
            raise ValueError(
                f"not_on_path có mã đã có trên lộ trình: {', '.join(listed)}."
            )
        if not all(is_skill_code(c) for c in self.not_on_path):
            raise ValueError("not_on_path chỉ gồm mã đúng định dạng.")
        if self.have_ignored != sorted(set(self.have_ignored)):
            raise ValueError("have_ignored phải xếp A–Z và không trùng.")
        bad = [c for c in self.have_ignored if c in on_path or not is_skill_code(c)]
        if bad:
            raise ValueError(
                f"have_ignored chỉ gồm mã đúng định dạng và không có trên lộ trình, sai ở: {', '.join(bad)}."
            )
        return self

    def _skills(self) -> list[PathSkill]:
        return [s for st in self.stages for s in st.skills]


class ExtractTrace(BaseModel):
    """Dấu vết lần gọi mô hình qua cổng extract (#350, AD-9): model, phiên bản prompt, phiên bản config, phiên bản bộ từ vựng và
    số token (#108 AC6) đã dùng."""

    model_config = _CONFIG

    model: Annotated[str, StringConstraints(min_length=1)]
    prompt_version: Annotated[str, StringConstraints(min_length=1)]
    config_version: Annotated[str, StringConstraints(min_length=1)]
    vocab_version: Annotated[str, StringConstraints(min_length=1)] = Field(default_factory=seed_version)
    """Đường cố vấn đọc bộ từ vựng gốc (`seed_version`), nên mặc định là phiên bản đó."""
    input_tokens: Annotated[int, Field(ge=0)] | None = None
    """Số token vào và ra mà nhà cung cấp báo; `null` khi không có số."""
    output_tokens: Annotated[int, Field(ge=0)] | None = None


class CvGapRow(BaseModel):
    """Đối chiếu một kỹ năng của ô entry với nội dung CV, độc lập với hồ sơ đã đánh dấu."""

    model_config = _CONFIG
    skill: SkillCode
    status: Literal["in_cv", "missing"]
    rate: Stat


class AdvisorRoadmapData(BaseModel):
    """Dữ liệu phản hồi của `POST /api/v1/advisor/roadmap`: phân tích CV + yêu cầu JD -> lộ trình roadmap.sh."""

    model_config = _CONFIG

    path: LearningPathData
    """Lộ trình từng chặng gắn số liệu JD thật từ `skill-rates` và đánh dấu kỹ năng đã có."""

    cv_skills: list[SkillCode]
    """Mã kỹ năng nhận diện từ CV (thuộc bộ từ vựng, tối đa 200)."""

    cv_gaps: list[CvGapRow]

    missing_core_skills: list[SkillCode]
    """Kỹ năng cốt lõi của ô JD chưa có trong CV/hồ sơ."""

    missing_common_skills: list[SkillCode]
    """Kỹ năng thường gặp của ô JD chưa có trong CV/hồ sơ."""

    advisor_summary: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    """Tóm tắt nhận xét cá nhân hóa giữa CV và yêu cầu tuyển dụng ở vị trí & cấp đã chọn."""

    generation_mode: Literal["llm", "market_fallback"]
    """`llm` nếu tổng hợp bằng LLM; `market_fallback` nếu dùng bộ đối chiếu từ dữ liệu thị trường."""

    extract: ExtractTrace | None
    """Model, `prompt_version` và `config_version` của lần gọi mô hình (#350); `null` khi không gọi mô hình."""
