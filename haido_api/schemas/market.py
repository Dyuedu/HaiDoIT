"""Hình `data` của các route thị trường. Envelope bọc ngoài nằm ở `haido_core.domain.envelope`.

Mã vai trò, cấp bậc, thành phố, nhóm kỹ năng là chuỗi snake_case tạm, chỉ dữ liệu biết;
#16 chốt mã thật. Ở đây không có enum nào cho chúng.
"""

import math
from collections import Counter
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from haido_api.schemas.skills import SkillCode
from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import (
    LANGUAGE_SCANNED,
    SALARY,
    SKILL_COUNT,
    WORK_MODEL_STATED,
    CellId,
    Meta,
    Ordinal,
    Stat,
    sample_n,
)
from haido_core.domain.language_shares import apportion_percent, share_values
from haido_core.domain.languages import LANGUAGES

_CONFIG = ConfigDict(extra="forbid", use_attribute_docstrings=True, revalidate_instances="always")


class CityShareRow(BaseModel):
    """Tỷ trọng của một thành phố trong số tin của vai trò, trên toàn quốc (FR-33)."""

    model_config = _CONFIG

    city: str
    """Mã thành phố. `other` gom các thành phố khác, `unknown` là tin không xác định thành phố."""

    share: Stat
    """Tỷ trọng, `kind = composition_share`. Dưới ngưỡng mẫu vẫn có giá trị, kèm `low_sample_shown`."""

    @model_validator(mode="after")
    def _loai_thuoc_do(self) -> Self:
        if self.share.kind is not MeasureKind.COMPOSITION_SHARE:
            raise ValueError(f"share phải là composition_share, nhận {self.share.kind}.")
        return self


class CitySharesData(BaseModel):
    """`data` của `GET /api/v1/city-shares`."""

    model_config = _CONFIG

    role: str
    """Vai trò đã chọn; `all` là mọi vai trò."""

    level: str
    """Cấp bậc lọc đã dùng (#163): `all` là mọi cấp bậc, `entry` là nhóm mới vào nghề, hoặc một cấp như `senior`."""

    years: str = "any"
    """Mốc số năm kinh nghiệm đã dùng (#280): `any` là mọi số năm (gồm tin không ghi), `N` là tin yêu cầu tối thiểu
    không quá N năm."""

    years_unstated_cell_id: CellId | None = None
    """Ô toàn quốc của các tin (cụm) của vai trò ở cấp đã chọn không ghi số năm, nên không được tính ở mốc `N`
    (#280). Số tin là `meta.cells[years_unstated_cell_id].n`. `null` khi `years = any`."""

    total_cell_id: CellId
    """Ô toàn quốc của vai trò ở cấp và mốc số năm đã chọn, mẫu số của mọi tỷ trọng. Cỡ mẫu ở
    `meta.cells[total_cell_id]`."""

    rows: Annotated[list[CityShareRow], Field(min_length=1)]
    """Mỗi thành phố một dòng, cộng dòng `other` và `unknown`. Tổng `share.value` bằng 1."""

    @model_validator(mode="after")
    def _tong_bang_mot(self) -> Self:
        if (self.years == "any") != (self.years_unstated_cell_id is None):
            raise ValueError("years_unstated_cell_id phải là null khi years = any và có giá trị khi years là một mốc.")
        trung = sorted(city for city, k in Counter(r.city for r in self.rows).items() if k > 1)
        if trung:
            raise ValueError(f"Mã thành phố bị trùng: {', '.join(trung)}.")
        thieu = [row.city for row in self.rows if row.share.value is None]
        if thieu:
            raise ValueError(f"Tỷ trọng phải có giá trị, thiếu ở: {', '.join(thieu)}.")
        total = math.fsum(row.share.value for row in self.rows if row.share.value is not None)
        if not math.isclose(total, 1.0, abs_tol=1e-9):
            raise ValueError(f"Tổng tỷ trọng phải bằng 1, nhận {total}.")
        return self


class SkillRateRow(BaseModel):
    """Tỷ lệ xuất hiện của một kỹ năng trong ô đã dùng."""

    model_config = _CONFIG

    skill: str
    """Mã kỹ năng, snake_case (#205), ví dụ `spring_boot`."""

    rate: Stat
    """Tỷ lệ xuất hiện, `kind = skill_rate`. Dưới ngưỡng mẫu là `null_data`, không có giá trị."""

    group: str | None
    """Nhóm kỹ năng theo θ: `core`, `common`, `company_specific`. `null` khi `rate` bị ẩn (`null_data`)."""

    have: bool = False
    """Mã kỹ năng có trong `have=` của request (AD-22, #149). Web tick theo cờ này, không tự so mã."""

    @model_validator(mode="after")
    def _nhom_theo_hien_thi(self) -> Self:
        if self.rate.kind is not MeasureKind.SKILL_RATE:
            raise ValueError(f"rate phải là skill_rate, nhận {self.rate.kind}.")
        if self.rate.display is DisplayState.NULL_DATA and self.group is not None:
            raise ValueError("rate là null_data thì group phải là null.")
        if self.rate.display is not DisplayState.NULL_DATA and self.group is None:
            raise ValueError("rate có giá trị thì group phải có.")
        return self


class SkillRatesData(BaseModel):
    """`data` của `GET /api/v1/skill-rates`."""

    model_config = _CONFIG

    role: str
    """Vai trò người dùng chọn."""

    level: str
    """Cấp bậc người dùng chọn."""

    cell_id: CellId
    """Ô thật sự dùng để tính. Khác ô đã chọn khi quay về ô rộng hơn; lý do ở `fallback_label`."""

    rows: list[SkillRateRow]
    """Mỗi kỹ năng của ô một dòng, theo thứ tự hiển thị: dòng có tỷ lệ trước, tỷ lệ giảm dần, rồi mã kỹ năng (#149).
    Web không sắp xếp lại."""

    core_size: Ordinal | None = None
    """Số dòng `group = core`. `null` khi mọi `rate` là `null_data` (chưa đủ dữ liệu để chia nhóm)."""

    have_core: Ordinal | None = None
    """Số dòng core có `have` (AD-22: web không đếm). `null` cùng lúc với `core_size`."""

    @model_validator(mode="after")
    def _cung_mot_o(self) -> Self:
        lech = sorted({row.rate.cell_id for row in self.rows} - {self.cell_id})
        if lech:
            raise ValueError(f"Mọi rate phải thuộc ô {self.cell_id!r}, có ô lạ: {', '.join(lech)}.")
        if (self.core_size is None) != (self.have_core is None):
            raise ValueError("core_size và have_core cùng null hoặc cùng có giá trị.")
        if self.core_size is not None and self.have_core is not None:
            core = [row for row in self.rows if row.group == "core"]
            if self.core_size != len(core) or self.have_core != sum(row.have for row in core):
                raise ValueError("core_size/have_core phải khớp các dòng core và cờ have của chúng.")
        return self


class NewcomerRoleRow(BaseModel):
    """Một vai trò trên màn người mới (#110): số tin entry-level, tỷ lệ, và n.

    Hai con số đếm nằm ở `meta.cells`: số tin entry-level là `meta.cells[entry_cell_id].n`,
    n của vai trò là `meta.cells[total_cell_id].n`.
    """

    model_config = _CONFIG

    role: str
    """Mã vai trò."""

    total_cell_id: CellId
    """Ô toàn quốc của vai trò (`vn.<role>`); `n` của ô là số tin của vai trò, mẫu số của `share`."""

    entry_cell_id: CellId
    """Ô entry-level của vai trò (`vn.<role>.entry`); `n` của ô là số tin entry-level."""

    share: Stat
    """Tỷ lệ tin entry-level trong số tin của vai trò, `kind = level_share`, `cell_id = total_cell_id`.
    Vai trò dưới ngưỡng mẫu là `null_data`, không có giá trị."""

    @model_validator(mode="after")
    def _ty_le_cua_vai_tro(self) -> Self:
        if self.share.kind is not MeasureKind.LEVEL_SHARE:
            raise ValueError(f"share phải là level_share, nhận {self.share.kind}.")
        if self.share.cell_id != self.total_cell_id:
            raise ValueError(
                f"share.cell_id phải là total_cell_id {self.total_cell_id!r}, nhận {self.share.cell_id!r}."
            )
        if self.entry_cell_id == self.total_cell_id:
            raise ValueError("entry_cell_id phải khác total_cell_id.")
        return self


class NewcomerRolesData(BaseModel):
    """`data` của `GET /api/v1/newcomer-roles`."""

    model_config = _CONFIG

    levels: Annotated[list[str], Field(min_length=1)]
    """Các cấp bậc được tính là entry-level, ví dụ `["intern", "fresher", "junior"]`."""

    rows: Annotated[list[NewcomerRoleRow], Field(min_length=1)]
    """Mỗi vai trò một dòng, theo thứ tự hiển thị: dòng có tỷ lệ trước, rồi dòng `null_data`;
    trong mỗi nhóm, số tin entry-level giảm dần rồi theo mã vai trò. Web không sắp xếp lại."""

    @model_validator(mode="after")
    def _khong_trung_vai_tro(self) -> Self:
        trung = sorted(role for role, k in Counter(r.role for r in self.rows).items() if k > 1)
        if trung:
            raise ValueError(f"Mã vai trò bị trùng: {', '.join(trung)}.")
        return self


SKILL_ROLES_LEVEL_GROUP = "entry"
"""Nhóm cấp bậc cố định của `skill-roles` (DEC-8, #134): Intern, Fresher, Junior gộp một."""


class SkillLabel(BaseModel):
    """Kỹ năng đã dùng, để màn ghi rõ nó khớp kỹ năng nào (AC 1 của #113)."""

    model_config = _CONFIG

    code: SkillCode
    """Mã kỹ năng trong bộ từ vựng, snake_case."""

    name_en: Annotated[str, Field(min_length=1)]
    """Tên tiếng Anh. Tên công nghệ, nên được có chữ số (`Python3`, `ISO 27001`) ngoài quy tắc DEC-6."""

    name_vi: Annotated[str, Field(min_length=1)]
    """Tên tiếng Việt, cùng quy tắc."""


class SkillRoleRow(BaseModel):
    """Tỷ lệ tin entry-level của một vai trò có nhắc kỹ năng (#166). Cỡ mẫu của tỷ lệ là
    `meta.cells[share.cell_id].n_by_measure["skill_count"]` (số tin đã quét kỹ năng, `n_scanned` của #101); `meta.cells[..].n`
    vẫn là số tin của ô, cùng số với `newcomer-roles`."""

    model_config = _CONFIG

    role: str
    """Mã vai trò."""

    share: Stat
    """Tỷ lệ, `kind = skill_rate`, `cell_id = vn.<role>.entry`. Dưới ngưỡng mẫu (theo `skill_count`, không theo `n` của
    ô) là `null_data`, không có giá trị; cỡ mẫu đó vẫn có ở `meta.cells` để màn ghi "not enough data (n/min_sample)".
    Đủ mẫu mà không tin nào nhắc là 0, không phải null."""

    @model_validator(mode="after")
    def _ty_le_cua_o_entry(self) -> Self:
        if self.share.kind is not MeasureKind.SKILL_RATE:
            raise ValueError(f"share phải là skill_rate, nhận {self.share.kind}.")
        expected = f"vn.{self.role}.{SKILL_ROLES_LEVEL_GROUP}"
        if self.share.cell_id != expected:
            raise ValueError(f"share.cell_id phải là {expected!r}, nhận {self.share.cell_id!r}.")
        return self


class SkillRolesData(BaseModel):
    """`data` của `GET /api/v1/skill-roles`."""

    model_config = _CONFIG

    skill: SkillLabel
    """Kỹ năng đã chọn, kèm tên."""

    level: str
    """Mã nhóm cấp bậc của mọi dòng (`entry`), cùng mã với tham số `level` của `skill-rates` và của `/ho-so-ky-nang`, để
    màn mở hồ sơ kỹ năng của một vai trò đúng cấp (#169, #111)."""

    levels: Annotated[list[str], Field(min_length=1)]
    """Các cấp bậc được tính là entry-level, ví dụ `["intern", "fresher", "junior"]`."""

    mentioned: bool
    """`false` khi không tin tuyển dụng hiện tại nào, ở cấp bậc nào, nhắc kỹ năng (AC 4 của #113): không chỉ entry-level,
    và kể cả khi mọi ô entry-level bị ẩn. Máy chủ tính từ ô mọi cấp; web không suy từ các dòng (AD-22). `true` mà mọi
    dòng hiện đều 0 là hợp lệ: tin nhắc nằm ở cấp khác hoặc ở ô dưới ngưỡng bị ẩn."""

    rows: Annotated[list[SkillRoleRow], Field(min_length=1)]
    """Mỗi vai trò một dòng, theo thứ tự hiển thị: dòng có tỷ lệ trước, tỷ lệ giảm dần rồi theo mã vai trò; sau đó dòng
    `null_data`, cỡ mẫu của phép đo giảm dần rồi theo mã vai trò. Web không sắp xếp lại."""

    @model_validator(mode="after")
    def _dong_nhat_quan(self) -> Self:
        if self.level != SKILL_ROLES_LEVEL_GROUP:
            raise ValueError(f"level phải là {SKILL_ROLES_LEVEL_GROUP!r}, nhận {self.level!r}.")
        trung = sorted(role for role, k in Counter(r.role for r in self.rows).items() if k > 1)
        if trung:
            raise ValueError(f"Mã vai trò bị trùng: {', '.join(trung)}.")
        shown = [r for r in self.rows if r.share.value is not None]
        hidden_from = next((i for i, r in enumerate(self.rows) if r.share.value is None), len(self.rows))
        if len(shown) != hidden_from:
            raise ValueError("Sai thứ tự: dòng null_data phải đứng sau mọi dòng có tỷ lệ.")
        keys = [(-(r.share.value or 0.0), r.role) for r in shown]
        if keys != sorted(keys):
            raise ValueError("Sai thứ tự: dòng có tỷ lệ phải theo tỷ lệ giảm dần rồi theo mã vai trò.")
        if not self.mentioned and any(r.share.value for r in shown):
            raise ValueError("mentioned = false nhưng có dòng hiện tỷ lệ lớn hơn 0.")
        return self

    def check_against_meta(self, meta: Meta) -> list[str]:
        """Thứ tự dòng `null_data` cần cỡ mẫu nên chỉ kiểm được cùng `meta` (gọi bởi `Envelope`): cỡ mẫu của phép đo giảm
        dần rồi mã vai trò, cả với nguồn thật (#168)."""
        hidden = [r for r in self.rows if r.share.value is None]
        sizes: dict[str, int] = {}
        for row in hidden:
            cell = meta.cells.get(row.share.cell_id)
            if cell is None:
                return []  # thiếu ô là lỗi của Envelope, không báo thêm ở đây
            sizes[row.role] = sample_n(row.share.kind, cell.n, cell.n_by_measure)
        keys = [(-sizes[r.role], r.role) for r in hidden]
        if keys != sorted(keys):
            return ["data.rows: dòng null_data phải theo cỡ mẫu của phép đo giảm dần rồi theo mã vai trò"]
        return []


class OverviewShare(BaseModel):
    """Một tỷ trọng có mã trên màn toàn cảnh (#327): một cấp bậc, một nơi làm việc, hay một mốc số năm."""

    model_config = _CONFIG

    code: str
    """Mã cấp bậc (`intern`…`lead`, `unknown`), mã nơi (`ha_noi`, `other_provinces`, `remote`…) hay mốc số năm
    (`0`, `1`, `4-5`, `over_5`, `none`)."""

    share: Stat
    """Tỷ trọng đã tính và đã qua `suppression_for` ở máy chủ. `n` của ô là số tin đếm được của phần này
    (tỷ trọng cấu phần) hoặc của cả nhóm (tỷ lệ cấp bậc)."""


class OverviewRole(BaseModel):
    """Một vai trò trên màn toàn cảnh (#327)."""

    model_config = _CONFIG

    role: str
    """Mã vai trò."""

    cell_id: CellId
    """Ô toàn quốc của vai trò (`vn.<role>`); `n` là số tin của vai trò, `seniority_mix` là số tin theo cấp."""

    entry_cell_id: CellId
    """Ô entry-level của vai trò (`vn.<role>.entry`); `n` là số tin Intern, Fresher, Junior."""

    share: Stat
    """Tỷ trọng của vai trò trong mọi tin IT, `composition_share`, `cell_id = cell_id`."""

    entry_share: Stat
    """Tỷ lệ tin entry-level trong số tin của vai trò, `level_share`, `cell_id = cell_id`."""

    level_mix: list[OverviewShare]
    """Tỷ lệ từng cấp trong số tin của vai trò, `level_share`, theo thứ tự `MarketOverviewData.levels`."""

    places: list[OverviewShare]
    """Tỷ trọng Hà Nội và TP.HCM trong số tin của vai trò, `composition_share`, ô `<city>.<role>`."""


class OverviewRanking(BaseModel):
    """Thứ tự vai trò theo số tin ở một cấp (#329): biểu đồ vai trò cạnh biểu đồ tròn đổi theo cấp đã chọn."""

    model_config = _CONFIG

    level: str
    """Mã cấp."""

    roles: list[str]
    """Mọi vai trò: nhiều tin ở cấp này trước, cùng số tin thì theo mã; `other` luôn ở cuối."""


class OverviewCityLead(BaseModel):
    """Hà Nội hay TP.HCM có nhiều tin IT hơn, và vai trò nào nghiêng về mỗi bên (#326, AD-22). Câu nhận định của web
    chỉ gọi tên theo đây, không tự so tỷ trọng."""

    model_config = _CONFIG

    more: Literal["ha_noi", "ho_chi_minh"]
    """Thành phố có nhiều tin IT hơn."""

    less: Literal["ha_noi", "ho_chi_minh"]
    """Thành phố còn lại."""

    roles_leaning_more: Annotated[list[str], Field(max_length=3)]
    """Tối đa ba vai trò (trừ `other`, chỉ vai trò có tỷ trọng hiện được) có nhiều tin ở `more` hơn ở `less`, theo
    thứ tự `roles`."""

    roles_leaning_less: Annotated[list[str], Field(max_length=3)]
    """Như trên, nhưng nhiều tin ở `less` hơn ở `more`."""


class MarketOverviewData(BaseModel):
    """`data` của `GET /api/v1/market-overview` (#327): toàn cảnh thị trường của một snapshot, mọi tỷ trọng đã tính."""

    model_config = _CONFIG

    total_cell_id: CellId
    """Ô toàn quốc mọi vai trò (`vn.all`); `n` là số tin IT đang mở, `seniority_mix` là số tin theo cấp."""

    entry_cell_id: CellId
    """Ô entry-level toàn quốc (`vn.all.entry`)."""

    levels: Annotated[list[str], Field(min_length=1)]
    """Cấp bậc theo thứ tự hiển thị: từng cấp chi tiết của `config/rules.toml`, `unknown` ở cuối."""

    entry_levels: Annotated[list[str], Field(min_length=1)]
    """Các cấp tính là mới vào nghề, ví dụ `["intern", "fresher", "junior"]`."""

    level_mix: list[OverviewShare]
    """Tỷ lệ từng cấp trong mọi tin IT, `level_share`, ô `total_cell_id`, theo thứ tự `levels`."""

    entry_share: Stat
    """Tỷ lệ tin entry-level trong mọi tin IT, `level_share`, ô `total_cell_id`."""

    big_cities_share: Stat
    """Tỷ trọng tin ở Hà Nội hoặc TP.HCM, `composition_share`, ô `big_cities.all`."""

    roles: Annotated[list[OverviewRole], Field(min_length=1)]
    """Mỗi vai trò một dòng: nhiều tin trước, cùng số tin thì theo mã; `other` luôn ở cuối. Web không sắp xếp lại."""

    places: Annotated[list[OverviewShare], Field(min_length=1)]
    """Nơi làm việc theo thứ tự hiển thị: Hà Nội, TP.HCM, Đà Nẵng, các tỉnh khác gộp (`other_provinces`), làm từ xa,
    nước ngoài, không xác định. `composition_share`, ô `<city>.all`."""

    levels_by_size: list[str]
    """Các cấp (trừ `unknown`), nhiều tin trước, cùng số tin thì theo thứ tự `levels`. Câu tóm tắt đọc từ đây."""

    roles_by_level: list[OverviewRanking]
    """Mỗi cấp của `levels` một thứ tự vai trò, theo đúng thứ tự `levels`."""

    roles_by_entry_share: list[str]
    """Vai trò có tỷ lệ người mới hiện được (trừ `other`), tỷ lệ cao trước, cùng tỷ lệ thì theo mã."""

    years: Annotated[list[OverviewShare], Field(min_length=1)]
    """Số năm kinh nghiệm tối thiểu tin yêu cầu, theo mốc của `config/rules.toml`: `0`, `1`, …, `over_<mốc cuối>`,
    rồi `none` (tin không ghi). `composition_share`, ô `vn.all.years_<mã>`; các phần cộng lại bằng `n` toàn quốc."""

    experience_open: bool | None
    """`true` khi tin không cần kinh nghiệm cộng tin không ghi số năm chiếm từ `EXPERIENCE_OPEN_SHARE` (40%) mọi tin
    trở lên, `false` khi dưới; `null` khi cả nhóm dưới ngưỡng mẫu (#326, AD-22: web không tự chia)."""

    city_lead: OverviewCityLead | None
    """Thành phố dẫn đầu và các vai trò nghiêng về mỗi bên; `null` khi một trong hai bên ẩn số hoặc hai bên bằng nhau."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        if [s.code for s in self.level_mix] != self.levels:
            raise ValueError("level_mix phải theo đúng thứ tự levels.")
        if not set(self.entry_levels) <= set(self.levels):
            raise ValueError("entry_levels phải nằm trong levels.")
        kinds = (
            [(f"level_mix[{s.code}]", s.share, MeasureKind.LEVEL_SHARE) for s in self.level_mix]
            + [("entry_share", self.entry_share, MeasureKind.LEVEL_SHARE)]
            + [("big_cities_share", self.big_cities_share, MeasureKind.COMPOSITION_SHARE)]
            + [(f"places[{s.code}]", s.share, MeasureKind.COMPOSITION_SHARE) for s in self.places]
            + [(f"years[{s.code}]", s.share, MeasureKind.COMPOSITION_SHARE) for s in self.years]
        )
        for row in self.roles:
            kinds += [(f"roles[{row.role}].share", row.share, MeasureKind.COMPOSITION_SHARE)]
            kinds += [(f"roles[{row.role}].entry_share", row.entry_share, MeasureKind.LEVEL_SHARE)]
            kinds += [(f"roles[{row.role}].level_mix", s.share, MeasureKind.LEVEL_SHARE) for s in row.level_mix]
            kinds += [(f"roles[{row.role}].places", s.share, MeasureKind.COMPOSITION_SHARE) for s in row.places]
            if [s.code for s in row.level_mix] != self.levels:
                raise ValueError(f"roles[{row.role}].level_mix phải theo đúng thứ tự levels.")
        sai = [path for path, stat, kind in kinds if stat.kind is not kind]
        if sai:
            raise ValueError(f"Sai loại thước đo ở: {', '.join(sai)}.")
        trung = sorted(role for role, k in Counter(r.role for r in self.roles).items() if k > 1)
        if trung:
            raise ValueError(f"Mã vai trò bị trùng: {', '.join(trung)}.")
        role_set = {r.role for r in self.roles}
        if [r.level for r in self.roles_by_level] != self.levels:
            raise ValueError("roles_by_level phải theo đúng thứ tự levels.")
        if any(sorted(r.roles) != sorted(role_set) for r in self.roles_by_level):
            raise ValueError("Mỗi thứ tự trong roles_by_level phải gồm đúng các vai trò của roles.")
        if sorted(self.levels_by_size) != sorted(lv for lv in self.levels if lv != "unknown"):
            raise ValueError("levels_by_size phải gồm đúng các cấp của levels trừ unknown.")
        if not set(self.roles_by_entry_share) <= role_set:
            raise ValueError("roles_by_entry_share có vai trò lạ.")
        return self


WORK_MODEL_UNSTATED_NOTE = "unstated_not_onsite"
"""Mã lưu ý cố định của `work_model.note`: nhiều tin không ghi kiểu làm việc; "không ghi" không có nghĩa là làm tại văn phòng.
Luôn có khi `status = measured`. Màn đổi mã này thành câu (#182)."""

WORK_MODEL_STATUSES = ("measured", "not_measured")


class CityDetailRoleRow(BaseModel):
    """Tỷ trọng của một vai trò trong số tin của thành phố ở cấp bậc và mốc số năm đã chọn (FR-33, #180)."""

    model_config = _CONFIG

    role: str
    """Mã vai trò. Mở hồ sơ kỹ năng của vai trò (#111) bằng mã này và `data.level`."""

    cell_id: CellId
    """Ô thành phố × vai trò × cấp × số năm: `<thành phố>.<vai trò>[.<cấp>][.y<N>]`. Cỡ mẫu ở `meta.cells[cell_id].n`."""

    share: Stat
    """`kind = composition_share`, bằng `n` của ô này chia `n` của `data.total_cell_id`. Dưới ngưỡng mẫu vẫn có giá trị, kèm
    `low_sample_shown` (mờ như trên bản đồ, NFR-8)."""

    @model_validator(mode="after")
    def _khop_o(self) -> Self:
        if self.share.kind is not MeasureKind.COMPOSITION_SHARE:
            raise ValueError(f"share phải là composition_share, nhận {self.share.kind}.")
        if self.share.cell_id != self.cell_id:
            raise ValueError(f"share.cell_id phải là {self.cell_id!r}, nhận {self.share.cell_id!r}.")
        return self


class CityEntryShare(BaseModel):
    """Tỷ lệ tin entry-level của thành phố, tính trên ô mọi cấp bất kể bộ lọc cấp (#180)."""

    model_config = _CONFIG

    share: Stat
    """`kind = level_share`, `cell_id = all_cell_id` (mẫu số). Dưới ngưỡng mẫu của ô mọi cấp là `null_data`. Snapshot thiếu ô
    mọi cấp hoặc ô entry của thành phố cũng là `null_data`, không phải lỗi: khi thiếu ô entry thì `cell_id = entry_cell_id`
    (meta ghi ô đó với `n = 0`, nên `null_data` khớp ngưỡng mẫu)."""

    entry_cell_id: CellId
    """Ô thành phố × mọi vai trò × nhóm `entry` (tử số)."""

    all_cell_id: CellId
    """Ô thành phố × mọi vai trò × mọi cấp (mẫu số), cùng mốc số năm với bộ lọc."""

    @model_validator(mode="after")
    def _khop_o(self) -> Self:
        if self.share.kind is not MeasureKind.LEVEL_SHARE:
            raise ValueError(f"share phải là level_share, nhận {self.share.kind}.")
        missing_entry = self.share.cell_id == self.entry_cell_id and self.share.display is DisplayState.NULL_DATA
        if self.share.cell_id != self.all_cell_id and not missing_entry:
            raise ValueError(f"share.cell_id phải là all_cell_id {self.all_cell_id!r}, nhận {self.share.cell_id!r}.")
        return self


class CityWorkModel(BaseModel):
    """Kiểu làm việc của thành phố, cho `data.role` (hoặc mọi vai trò) ở cấp bậc và mốc số năm đã chọn (#164, #180).

    Tin không ghi kiểu làm việc là `unstated`, không bao giờ tính vào `onsite`. Số tin có ghi (`remote + hybrid + onsite`) là
    `meta.cells[cell_id].n_by_measure.work_model_stated`: dưới ngưỡng mẫu thì `remote`, `hybrid`, `onsite` là `null_data` và màn ghi
    "chưa đủ dữ liệu (X/30 tin có ghi kiểu làm việc)", X là số đó. `unstated` luôn có giá trị.
    """

    model_config = _CONFIG

    status: Literal["measured", "not_measured"]
    """`not_measured`: snapshot chưa đo kiểu làm việc (ô ghi trước migration 0011), bốn tỷ trọng đều `null`."""

    cell_id: CellId
    """Ô mà bốn tỷ trọng đọc: thành phố × `role` (hoặc mọi vai trò) × cấp × số năm."""

    remote: Stat | None
    hybrid: Stat | None
    onsite: Stat | None
    """`kind = work_model_share`, số tin của kiểu đó chia `n` của ô. `null_data` khi số tin có ghi dưới ngưỡng mẫu."""

    unstated: Stat | None
    """`kind = composition_share`, số tin không ghi kiểu làm việc chia `n` của ô; luôn có giá trị khi `measured`."""

    note: Literal["unstated_not_onsite"] | None
    """Lưu ý cố định `unstated_not_onsite` khi `measured` (luôn có), `null` khi `not_measured`."""

    mostly_unstated: bool | None
    """`true` khi hơn nửa số tin của ô không ghi kiểu làm việc (`unstated * 2 > n`; đúng một nửa là `false`): màn nhấn mạnh
    lưu ý. `null` khi `not_measured`."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        stats = {"remote": self.remote, "hybrid": self.hybrid, "onsite": self.onsite}
        if self.status == "not_measured":
            if (
                self.unstated is not None
                or self.note is not None
                or self.mostly_unstated is not None
                or any(s is not None for s in stats.values())
            ):
                raise ValueError("status = not_measured thì bốn tỷ trọng, note và mostly_unstated phải là null.")
            return self
        if self.unstated is None or any(s is None for s in stats.values()):
            raise ValueError("status = measured thì remote, hybrid, onsite, unstated đều phải có.")
        for name, stat in (*stats.items(), ("unstated", self.unstated)):
            assert stat is not None
            want = MeasureKind.COMPOSITION_SHARE if name == "unstated" else MeasureKind.WORK_MODEL_SHARE
            if stat.kind is not want:
                raise ValueError(f"{name} phải là {want}, nhận {stat.kind}.")
            if stat.cell_id != self.cell_id:
                raise ValueError(f"{name}.cell_id phải là {self.cell_id!r}, nhận {stat.cell_id!r}.")
        hidden = [s.value is None for s in stats.values() if s is not None]
        if any(hidden) and not all(hidden):
            raise ValueError("remote, hybrid, onsite cùng có giá trị hoặc cùng null_data.")
        if self.unstated.value is None:
            raise ValueError("unstated luôn có giá trị.")
        if self.note != WORK_MODEL_UNSTATED_NOTE:
            raise ValueError(f"status = measured thì note luôn là {WORK_MODEL_UNSTATED_NOTE!r}.")
        if self.mostly_unstated is None or self.mostly_unstated != (self.unstated.value > 0.5):
            raise ValueError("mostly_unstated phải là true đúng khi unstated lớn hơn một nửa.")
        if not any(hidden):
            total = math.fsum(s.value for s in (*stats.values(), self.unstated) if s is not None and s.value is not None)
            if not math.isclose(total, 1.0, abs_tol=1e-9):
                raise ValueError(f"Bốn tỷ trọng kiểu làm việc phải cộng bằng 1, nhận {total}.")
        return self


class CityDetailData(BaseModel):
    """`data` của `GET /api/v1/city-detail` (FR-34, #180)."""

    model_config = _CONFIG

    city: str
    """Mã thành phố đã chọn."""

    level: str
    """Cấp bậc lọc đã dùng, như `city-shares`; mặc định `entry` (DEC-8)."""

    years: str = "any"
    """Mốc số năm đã dùng, như `city-shares` (#280)."""

    role: str | None
    """Vai trò đã chọn cho `work_model`, hoặc `null` là mọi vai trò. Không đổi danh sách `roles`."""

    total_cell_id: CellId
    """Ô thành phố × mọi vai trò × cấp × số năm, mẫu số của mọi `roles[].share`."""

    roles: Annotated[list[CityDetailRoleRow], Field(min_length=1)]
    """Mỗi vai trò của `config/rules.toml` có tin ở thành phố này ở bộ lọc một dòng; vai trò 0 tin bị bỏ. Thứ tự do máy
    chủ quyết: `n` giảm dần rồi mã vai trò. Web không sắp xếp lại."""

    entry_share: CityEntryShare
    """Tỷ lệ tin entry-level của thành phố."""

    work_model: CityWorkModel
    """Kiểu làm việc."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        trung = sorted(role for role, k in Counter(r.role for r in self.roles).items() if k > 1)
        if trung:
            raise ValueError(f"Mã vai trò bị trùng: {', '.join(trung)}.")
        return self

    def check_against_meta(self, meta: Meta) -> list[str]:
        """Thứ tự dòng và tỷ trọng cần `n` của ô nên chỉ kiểm được cùng `meta` (gọi bởi `Envelope`)."""
        total = meta.cells.get(self.total_cell_id)
        sizes = {r.role: meta.cells.get(r.cell_id) for r in self.roles}
        if total is None or any(c is None for c in sizes.values()):
            return []  # thiếu ô là lỗi của Envelope, không báo thêm ở đây
        loi: list[str] = []
        work = self.work_model
        if work.status == "measured":
            wm_cell = meta.cells.get(work.cell_id)
            if wm_cell is None or WORK_MODEL_STATED not in wm_cell.n_by_measure:
                loi.append(f"work_model đã đo thì meta.cells[{work.cell_id!r}].n_by_measure phải có {WORK_MODEL_STATED}")
        ns = [(-(c.n if c else 0), r.role) for r in self.roles for c in [sizes[r.role]]]
        if ns != sorted(ns):
            loi.append("Sai thứ tự: dòng vai trò phải theo n giảm dần rồi theo mã vai trò")
        for r in self.roles:
            c = sizes[r.role]
            if c is not None and r.share.value is not None and total.n and not math.isclose(r.share.value, c.n / total.n, abs_tol=1e-9):
                loi.append(f"roles[{r.role}].share phải bằng n của ô chia n của total_cell_id")
        if math.fsum((sizes[r.role].n if sizes[r.role] else 0) for r in self.roles) > total.n:
            loi.append("Tổng n của các vai trò vượt n của total_cell_id")
        return loi


class LanguageBucket(BaseModel):
    """Một mức (bắt buộc, điểm cộng, không nhắc) của một ngôn ngữ: số tin và tỷ trọng (#175)."""

    model_config = _CONFIG

    count: Ordinal
    """Số cụm entry-level ở mức này. Ba mức của một ngôn ngữ cộng bằng `data.n`."""

    share: Stat
    """`kind = language_share`, `count / data.n` đã chia phần trăm nguyên cộng đúng 100 (`apportion_percent`, phương pháp phần dư lớn
    nhất), nên ba tỷ trọng của một ngôn ngữ cộng đúng 1,0. Web chỉ in, không cộng, không làm tròn lại."""


class LanguageShare(BaseModel):
    """Ba mức của một ngôn ngữ (#175)."""

    model_config = _CONFIG

    language: Literal["english", "japanese"]
    required: LanguageBucket
    """Tin yêu cầu ngôn ngữ (bất kỳ lượt nhắc nào là bắt buộc thì cả tin là bắt buộc)."""
    plus: LanguageBucket
    """Tin chỉ nêu ngôn ngữ là điểm cộng, lợi thế hay ưu tiên: không nằm ở `required`."""
    absent: LanguageBucket
    """Tin đã quét mà không nhắc ngôn ngữ."""

    def buckets(self) -> tuple[LanguageBucket, LanguageBucket, LanguageBucket]:
        return (self.required, self.plus, self.absent)


class LanguageSharesData(BaseModel):
    """`data` của `GET /api/v1/language-shares` (US-A6 #115, #175)."""

    model_config = _CONFIG

    role: str
    """Vai trò đã chọn."""

    level: str
    """Cấp bậc: luôn `entry` (Intern, Fresher, Junior gộp một)."""

    cell_id: CellId
    """Ô entry toàn quốc `vn.<vai trò>.entry`; mọi `Stat` của response dùng ô này."""

    status: Literal["ok", "not_enough_data"]
    """`not_enough_data` khi `n` dưới `meta.thresholds.min_sample`: `languages` rỗng, màn ghi "Chưa đủ dữ liệu (n/min_sample)"."""

    n: Ordinal
    """Số cụm entry-level đã quét ngoại ngữ (có văn bản JD và nhãn ngoại ngữ): mẫu số của mọi tỷ trọng, cũng là
    `meta.cells[cell_id].n_by_measure.language_scanned`. Nhỏ hơn hoặc bằng `meta.cells[cell_id].n`."""

    n_entry: Ordinal
    """Số tin entry-level của vai trò (`meta.cells[cell_id].n`), kể cả tin chưa đọc được ngoại ngữ. `n` nhỏ hơn `n_entry` khi có tin
    thiếu văn bản JD: màn ghi "Đọc được n/n_entry tin entry" để "52 tin entry, chỉ đọc 20" nhìn thấy được. Cổng 30 tính trên `n`."""

    languages: list[LanguageShare]
    """Tiếng Anh rồi tiếng Nhật khi `status = ok`; rỗng khi `not_enough_data`."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        if self.level != "entry":
            raise ValueError(f"level phải là 'entry', nhận {self.level!r}.")
        if self.n > self.n_entry:
            raise ValueError(f"n = {self.n} (tin đã đọc) không được vượt n_entry = {self.n_entry} (tin entry của vai trò).")
        if self.status == "not_enough_data":
            if self.languages:
                raise ValueError("status = not_enough_data thì languages phải rỗng.")
            return self
        if [lang.language for lang in self.languages] != list(LANGUAGES):
            raise ValueError(f"status = ok thì languages phải là {list(LANGUAGES)} theo thứ tự.")
        for lang in self.languages:
            counts = tuple(b.count for b in lang.buckets())
            if sum(counts) != self.n:
                raise ValueError(f"{lang.language}: ba số đếm cộng {sum(counts)}, phải bằng n = {self.n}.")
            want = share_values(apportion_percent(counts))
            for name, bucket, expected in zip(("required", "plus", "absent"), lang.buckets(), want, strict=True):
                stat = bucket.share
                if stat.kind is not MeasureKind.LANGUAGE_SHARE:
                    raise ValueError(f"{lang.language}.{name}.share phải là language_share, nhận {stat.kind}.")
                if stat.cell_id != self.cell_id:
                    raise ValueError(f"{lang.language}.{name}.share.cell_id phải là {self.cell_id!r}.")
                if stat.display is not DisplayState.SHOWN or stat.value != expected:
                    raise ValueError(f"{lang.language}.{name}.share phải là {expected} (chia phần trăm nguyên, display shown).")
        return self

    def check_against_meta(self, meta: Meta) -> list[str]:
        """Trạng thái và `n` cần ngưỡng và ô nên chỉ kiểm được cùng `meta` (gọi bởi `Envelope`)."""
        cell = meta.cells.get(self.cell_id)
        if cell is None:
            return []  # thiếu ô là lỗi của Envelope, không báo thêm ở đây
        loi: list[str] = []
        if cell.n != self.n_entry:
            loi.append(f"data.n_entry phải bằng meta.cells[{self.cell_id!r}].n")
        if cell.n_by_measure.get(LANGUAGE_SCANNED) != self.n:
            loi.append(f"data.n phải bằng meta.cells[{self.cell_id!r}].n_by_measure.{LANGUAGE_SCANNED}")
        enough = self.n >= meta.thresholds.min_sample
        if enough != (self.status == "ok"):
            loi.append("data.status phải là ok đúng khi n đạt meta.thresholds.min_sample")
        return loi


PAIR_LIMIT = 10
"""Số cặp tối đa của `GET /api/v1/skill-pairs` (US-A8 #117), sau khi lọc."""


class SkillRef(BaseModel):
    """Một kỹ năng của cặp: mã và tên hiển thị (#184)."""

    model_config = _CONFIG

    code: SkillCode
    """Mã kỹ năng trong bộ từ vựng, snake_case."""

    name: Annotated[str, Field(min_length=1)]
    """Tên hiển thị tiếng Việt của bộ từ vựng (`name_vi`, cùng quy tắc với `GET /api/v1/skills`)."""


class SkillPair(BaseModel):
    """Một cặp kỹ năng cùng nằm trong tin entry-level của vai trò (#184)."""

    model_config = _CONFIG

    skills: Annotated[list[SkillRef], Field(min_length=2, max_length=2)]
    """Hai kỹ năng khác nhau. Không lọc: theo thứ tự mã. Có lọc `skill`: kỹ năng đã lọc luôn đứng đầu."""

    count: Ordinal
    """Số cụm entry-level đã quét có cả hai kỹ năng (từ 1)."""

    share: Stat
    """`kind = pair_share`, `count / data.n`. Web chỉ in, không tính (AD-22)."""


class SkillPairsData(BaseModel):
    """`data` của `GET /api/v1/skill-pairs` (US-A8 #117, #184)."""

    model_config = _CONFIG

    role: str
    """Vai trò đã chọn."""

    level: str
    """Cấp bậc: luôn `entry` (Intern, Fresher, Junior gộp một)."""

    cell_id: CellId
    """Ô entry toàn quốc `vn.<vai trò>.entry`; mọi `Stat` của response dùng ô này."""

    status: Literal["ok", "not_enough_data"]
    """`not_enough_data` khi `n` dưới `meta.thresholds.min_sample`: `pairs` rỗng, màn ghi "Chưa đủ dữ liệu (n/min_sample)"."""

    n: Ordinal
    """Số cụm entry-level đã quét kỹ năng: mẫu số của mọi tỷ trọng, cũng là `meta.cells[cell_id].n_by_measure.skill_count`."""

    n_entry: Ordinal
    """Số tin entry-level của vai trò (`meta.cells[cell_id].n`), kể cả tin chưa quét kỹ năng."""

    skill: SkillRef | None
    """Kỹ năng đã lọc (`?skill=`), `null` khi không lọc."""

    pairs: Annotated[list[SkillPair], Field(max_length=PAIR_LIMIT)]
    """Tối đa 10 cặp, theo số cụm giảm dần rồi `(skills[0].code, skills[1].code)` tăng dần; web không sắp xếp lại. Rỗng khi
    `not_enough_data`, hoặc khi `ok` mà chưa thấy cặp nào (ví dụ kỹ năng đã lọc không đi cùng kỹ năng nào)."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        if self.level != "entry":
            raise ValueError(f"level phải là 'entry', nhận {self.level!r}.")
        if self.n > self.n_entry:
            raise ValueError(f"n = {self.n} (tin đã quét) không được vượt n_entry = {self.n_entry} (tin entry của vai trò).")
        if self.status == "not_enough_data" and self.pairs:
            raise ValueError("status = not_enough_data thì pairs phải rỗng.")
        previous: tuple[int, str, str] | None = None
        for pair in self.pairs:
            first, second = pair.skills[0].code, pair.skills[1].code
            if first == second:
                raise ValueError(f"cặp ({first}, {second}) phải gồm hai kỹ năng khác nhau.")
            if self.skill is None:
                if first >= second:
                    raise ValueError(f"cặp không lọc phải theo thứ tự mã, nhận ({first}, {second}).")
            elif first != self.skill.code:
                raise ValueError(f"lọc theo {self.skill.code!r} thì kỹ năng đó phải đứng đầu cặp, nhận {first!r}.")
            if not 1 <= pair.count <= self.n:
                raise ValueError(f"count = {pair.count} của cặp ({first}, {second}) phải từ 1 đến n = {self.n}.")
            stat = pair.share
            if stat.kind is not MeasureKind.PAIR_SHARE or stat.cell_id != self.cell_id:
                raise ValueError(f"share của cặp ({first}, {second}) phải là pair_share của ô {self.cell_id!r}.")
            if stat.display is not DisplayState.SHOWN or stat.value != pair.count / self.n:
                raise ValueError(f"share của cặp ({first}, {second}) phải là count / n, display shown.")
            key = (-pair.count, first, second)
            if previous is not None and key < previous:
                raise ValueError("pairs phải theo số cụm giảm dần rồi mã kỹ năng tăng dần.")
            previous = key
        return self

    def check_against_meta(self, meta: Meta) -> list[str]:
        """Trạng thái và `n` cần ngưỡng và ô nên chỉ kiểm được cùng `meta` (gọi bởi `Envelope`)."""
        cell = meta.cells.get(self.cell_id)
        if cell is None:
            return []  # thiếu ô là lỗi của Envelope, không báo thêm ở đây
        loi: list[str] = []
        if cell.n != self.n_entry:
            loi.append(f"data.n_entry phải bằng meta.cells[{self.cell_id!r}].n")
        if cell.n_by_measure.get(SKILL_COUNT) != self.n:
            loi.append(f"data.n phải bằng meta.cells[{self.cell_id!r}].n_by_measure.{SKILL_COUNT}")
        enough = self.n >= meta.thresholds.min_sample
        if enough != (self.status == "ok"):
            loi.append("data.status phải là ok đúng khi n đạt meta.thresholds.min_sample")
        return loi


RISE_LIMIT = 5
"""Số kỹ năng tăng tỷ lệ tối đa của một bước trên `GET /api/v1/level-ladder` (US-A9 #118)."""


class LadderPay(BaseModel):
    """Lương đăng tuyển của một cấp (#191, #118 AC4, DEC-10 #136): trung vị và khoảng giữa P25–P75, VND một tháng gross, hoặc "chưa đủ dữ liệu".

    Chỉ là lương CÔNG BỐ của các nguồn có công bố, không phải lương thực nhận; không bao giờ là trung bình; không dùng để xếp vai trò."""

    model_config = _CONFIG

    status: Literal["ok", "not_enough_data"]
    """`ok` khi `n_stated >= meta.thresholds.min_sample` (30); không thì `not_enough_data` và ba mốc là `null_data`, không có số thay thế."""

    n_stated: Ordinal
    """Số tin của cấp có ghi lương dạng số (X của "X/30"), bằng `meta.cells[cell_id].n_by_measure.salary`. Hiện ở cả hai trạng thái;
    không bao giờ lớn hơn `LadderLevel.count`. Là số đếm, không bị ẩn dưới ngưỡng."""

    p25: Stat
    """P25 của lương đăng tuyển (VND một tháng, `kind = percentile`, ô của cấp). `null_data` khi `not_enough_data`."""

    p50: Stat
    """Trung vị."""

    p75: Stat
    """P75."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        stats = (self.p25, self.p50, self.p75)
        if any(s.kind is not MeasureKind.PERCENTILE for s in stats):
            raise ValueError("pay: p25, p50, p75 phải là percentile.")
        if len({s.cell_id for s in stats}) != 1:
            raise ValueError("pay: p25, p50, p75 phải cùng một ô.")
        want = DisplayState.SHOWN if self.status == "ok" else DisplayState.NULL_DATA
        if any(s.display is not want for s in stats):
            raise ValueError(f"pay: status = {self.status} thì ba mốc phải là {want.value}.")
        if self.status == "ok":
            values = [s.value for s in stats]
            if None in values or not values[0] <= values[1] <= values[2]:  # type: ignore[operator]
                raise ValueError("pay: p25 <= p50 <= p75.")
        return self


class LadderLevel(BaseModel):
    """Một cấp của thang: số tin, số tin đã quét kỹ năng và lương đăng tuyển (#188, #189, #191)."""

    model_config = _CONFIG

    level: str
    """Mã cấp thô của `[labels.level]`: intern, fresher, junior, mid, senior, lead."""

    count: Ordinal
    """Số tin của vai trò ở cấp này, toàn quốc (`seniority_mix` của ô mọi cấp); 0 khi cấp không có tin. Là số đếm, không bị ẩn dưới ngưỡng."""

    cell_id: CellId
    """Ô `vn.<vai trò>.<cấp>`: `meta.cells[cell_id].n = count`."""

    n_scanned: Ordinal
    """Số tin đã quét kỹ năng của ô cấp này (`meta.cells[cell_id].n_by_measure.skill_count`); 0 khi chưa có hàng tỷ lệ."""

    pay: LadderPay
    """Lương đăng tuyển của cấp (#191), cùng ô `cell_id`. Cấp không có tin vẫn có `pay`, `not_enough_data` với `n_stated = 0`."""


class LadderSkill(BaseModel):
    """Một kỹ năng có tỷ lệ tăng giữa hai cấp (#190)."""

    model_config = _CONFIG

    skill: SkillRef
    """Mã và tên hiển thị."""

    lower: Stat
    """Tỷ lệ ở cấp dưới (`kind = skill_rate`, ô của cấp dưới). Web chỉ in, không tính hiệu (AD-22)."""

    upper: Stat
    """Tỷ lệ ở cấp trên (`kind = skill_rate`, ô của cấp trên), lớn hơn `lower`."""


class LadderStep(BaseModel):
    """Một bước giữa hai cấp liền kề (#190)."""

    model_config = _CONFIG

    lower: str
    """Cấp dưới của bước."""

    upper: str
    """Cấp trên của bước, liền sau `lower` trong thang."""

    status: Literal["ok", "not_enough_data"]
    """`ok` khi cả hai cấp có `n_scanned >= meta.thresholds.min_sample`; không thì `not_enough_data` và `skills` rỗng."""

    skills: Annotated[list[LadderSkill], Field(max_length=RISE_LIMIT)]
    """Tối đa 5 kỹ năng có tỷ lệ ở cấp trên lớn hơn cấp dưới, theo mức tăng giảm dần, rồi tỷ lệ cấp trên giảm dần, rồi mã tăng dần.
    Web không sắp xếp lại. Rỗng khi `not_enough_data`, hoặc khi `ok` mà không kỹ năng nào tăng."""


class LevelLadderData(BaseModel):
    """`data` của `GET /api/v1/level-ladder` (US-A9 #118, #188)."""

    model_config = _CONFIG

    role: str
    """Vai trò đã chọn."""

    cell_id: CellId
    """Ô toàn quốc mọi cấp của vai trò (`vn.<vai trò>`); `meta.cells[cell_id].n = n_total`."""

    n_total: Ordinal
    """Số tin của vai trò ở mọi cấp, toàn quốc."""

    levels: Annotated[list[LadderLevel], Field(min_length=2)]
    """Các cấp từ Intern đến Lead theo thứ tự của thang (sáu cấp của `[labels.level]` trừ `unknown`)."""

    steps: Annotated[list[LadderStep], Field(min_length=1)]
    """Mỗi bước nối hai cấp liền kề, theo thứ tự của thang: số bước = số cấp - 1."""

    @model_validator(mode="after")
    def _nhat_quan(self) -> Self:
        codes = [lv.level for lv in self.levels]
        if len(set(codes)) != len(codes):
            raise ValueError("levels có cấp lặp.")
        if len(self.steps) != len(codes) - 1:
            raise ValueError(f"cần {len(codes) - 1} bước cho {len(codes)} cấp, nhận {len(self.steps)}.")
        for step, lower, upper in zip(self.steps, codes, codes[1:], strict=False):
            if (step.lower, step.upper) != (lower, upper):
                raise ValueError(f"steps phải nối hai cấp liền kề theo thứ tự, nhận {step.lower}->{step.upper}, cần {lower}->{upper}.")
            for item in step.skills:
                if item.lower.kind is not MeasureKind.SKILL_RATE or item.upper.kind is not MeasureKind.SKILL_RATE:
                    raise ValueError(f"tỷ lệ của {item.skill.code} phải là skill_rate.")
                if item.lower.cell_id != self.levels[codes.index(lower)].cell_id or item.upper.cell_id != self.levels[codes.index(upper)].cell_id:
                    raise ValueError(f"tỷ lệ của {item.skill.code} phải thuộc ô của hai cấp của bước.")
                if item.lower.value is None or item.upper.value is None or not item.upper.value > item.lower.value:
                    raise ValueError(f"kỹ năng {item.skill.code} chỉ được vào bước khi tỷ lệ cấp trên lớn hơn cấp dưới.")
            if step.status == "not_enough_data" and step.skills:
                raise ValueError("status = not_enough_data thì skills phải rỗng.")
        return self

    def check_against_meta(self, meta: Meta) -> list[str]:
        """Số đếm và trạng thái của bước cần ô và ngưỡng nên chỉ kiểm được cùng `meta` (gọi bởi `Envelope`)."""
        loi: list[str] = []
        root = meta.cells.get(self.cell_id)
        if root is not None and root.n != self.n_total:
            loi.append(f"data.n_total phải bằng meta.cells[{self.cell_id!r}].n")
        scanned: dict[str, int] = {}
        for lv in self.levels:
            cell = meta.cells.get(lv.cell_id)
            if cell is None:
                continue
            if cell.n != lv.count:
                loi.append(f"levels[{lv.level}].count phải bằng meta.cells[{lv.cell_id!r}].n")
            if cell.n_by_measure.get(SKILL_COUNT) != lv.n_scanned:
                loi.append(f"levels[{lv.level}].n_scanned phải bằng meta.cells[{lv.cell_id!r}].n_by_measure.{SKILL_COUNT}")
            scanned[lv.level] = lv.n_scanned
            stated = cell.n_by_measure.get(SALARY)
            if stated != lv.pay.n_stated:
                loi.append(f"levels[{lv.level}].pay.n_stated phải bằng meta.cells[{lv.cell_id!r}].n_by_measure.{SALARY}")
            if lv.pay.n_stated > lv.count:
                loi.append(f"levels[{lv.level}].pay.n_stated không được lớn hơn count")
            if lv.pay.p50.cell_id != lv.cell_id:
                loi.append(f"levels[{lv.level}].pay phải thuộc ô {lv.cell_id!r}")
            if (lv.pay.n_stated >= meta.thresholds.min_sample) != (lv.pay.status == "ok"):
                loi.append(f"levels[{lv.level}].pay.status phải là ok đúng khi n_stated đạt meta.thresholds.min_sample")
        for step in self.steps:
            enough = scanned.get(step.lower, 0) >= meta.thresholds.min_sample and scanned.get(step.upper, 0) >= meta.thresholds.min_sample
            if enough != (step.status == "ok"):
                loi.append(f"steps[{step.lower}->{step.upper}].status phải là ok đúng khi cả hai cấp đạt meta.thresholds.min_sample")
        return loi
