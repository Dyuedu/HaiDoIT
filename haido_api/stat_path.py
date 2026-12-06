"""Nội dung lộ trình học và phép ghép nó với tỷ lệ thật (#216).

`content/learning_path.json` giữ chủ đề, đồ thị, lời dẫn và tài liệu của từng vai trò. Không có bước giảng viên rà soát
(DEC-14, #371): vai trò có trong file là hiện ngay. Nội dung được rà soát trong PR và được kiểm tự động lúc nạp; sai là
`ValueError` nêu vai trò và mã kỹ năng, không bao giờ nạp nửa vời.

Nút trên lộ trình là kỹ năng `core` và `common` của ô cộng mọi tổ tiên của chúng trên đồ thị. Tổ tiên hiếm ghi
`company_specific` và là kỹ năng nền tảng (FR-20); kỹ năng hiếm không ai cần thì bỏ. Chặng là chủ đề của nút; chủ đề không
còn nút nào thì bỏ.
"""

import json
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from haido_api.learning_path import (
    PathGraphError,
    Topic,
    apply_have,
    build_stages,
    topic_stages,
)
from haido_api.schemas.learning_path import LearningPathData, PathStatus
from haido_api.schemas.market import SkillRatesData
from haido_core.domain.display_policy import DisplayState, MeasureKind
from haido_core.domain.envelope import Stat
from haido_core.vocab.skills import find_seed_skill

PATH_FILE = Path(__file__).parent / "content" / "learning_path.json"

_COMPANY_SPECIFIC = "company_specific"
_ROLE_KEYS = {"skills", "topics"}


@dataclass(frozen=True)
class RolePath:
    """Nội dung lộ trình của một vai trò."""

    topics: list[Topic]
    nodes: dict[str, dict[str, Any]]


def load_paths(file: Path = PATH_FILE) -> dict[str, RolePath]:
    """Nội dung mọi vai trò.

    Raises:
        ValueError: file không phải JSON hay sai hình dạng, khóa lạ hay còn sót `review`, mã kỹ năng ngoài từ vựng hoặc
            trùng, lời dẫn hay tài liệu sai, `requires` trỏ tới mã không có nút, kỹ năng của chủ đề không có nút hay nằm
            ở hai chủ đề, hoặc đồ thị trái chủ đề (`PathGraphError`). Thông báo luôn nêu vai trò, và mã kỹ năng khi có.
    """
    try:
        raw = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:  # là ValueError nhưng nói rõ file nào
        raise ValueError(f"Lộ trình {file.name}: không phải JSON hợp lệ ({exc}).") from exc
    if not isinstance(raw, dict) or not isinstance(raw.get("roles"), dict):
        raise ValueError("Lộ trình: file phải là object có khóa 'roles' là object.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
    return {role: _load_role(role, entry) for role, entry in raw["roles"].items()}


def _load_role(role: str, entry: object) -> RolePath:
    if not isinstance(entry, dict) or set(entry) != _ROLE_KEYS:
        raise ValueError(f"Lộ trình {role}: phải là object có đúng các khóa {sorted(_ROLE_KEYS)} (không còn 'review', DEC-14).")
    if not isinstance(entry["skills"], list) or not isinstance(entry["topics"], list):
        raise ValueError(f"Lộ trình {role}: 'skills' và 'topics' phải là list.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
    nodes = _check_nodes(role, entry["skills"])
    topics = _check_topics(role, entry["topics"], nodes)
    requires = {code: node["requires"] for code, node in nodes.items()}
    for code, needs in requires.items():
        for need in needs:
            if need not in nodes:
                raise ValueError(f"Lộ trình {role}, kỹ năng {code}: 'requires' có {need} nhưng {need} không có nút của vai trò.")
    try:
        topic_stages(topics, requires)
    except PathGraphError as exc:
        raise PathGraphError(f"Lộ trình {role}: {exc}") from exc
    return RolePath(topics, nodes)


def _check_nodes(role: str, skills: list[Any]) -> dict[str, dict[str, Any]]:
    nodes: dict[str, dict[str, Any]] = {}
    for position, node in enumerate(skills):
        if not isinstance(node, dict) or not isinstance(node.get("skill"), str):
            raise ValueError(f"Lộ trình {role}, nút thứ {position}: phải là object có 'skill' là chuỗi.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
        code = node["skill"]
        where = f"Lộ trình {role}, kỹ năng {code}"
        if code in nodes:
            raise ValueError(f"{where}: có hai nút cùng mã.")
        if find_seed_skill(code) is None:
            raise ValueError(f"{where}: mã không có trong từ vựng.")
        requires = node.get("requires")
        if not isinstance(requires, list) or not all(isinstance(need, str) for need in requires):
            raise ValueError(f"{where}: 'requires' phải là list chuỗi.")
        if not isinstance(node.get("foundation"), bool):
            raise ValueError(f"{where}: 'foundation' phải là bool.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
        blurb = node.get("blurb")
        if not isinstance(blurb, str) or not blurb.strip():
            raise ValueError(f"{where}: 'blurb' phải là chuỗi không rỗng.")
        resource = node.get("resource")
        title = resource.get("title") if isinstance(resource, dict) else None
        url = resource.get("url") if isinstance(resource, dict) else None
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"{where}: 'resource.title' phải là chuỗi không rỗng.")
        if not isinstance(url, str) or not _is_https_url(url):
            raise ValueError(f"{where}: 'resource.url' phải là URL https:// có tên miền.")
        nodes[code] = node
    return nodes


def _is_https_url(url: str) -> bool:
    parts = urlparse(url)
    return parts.scheme == "https" and bool(parts.netloc.strip())


def _check_topics(role: str, raw_topics: list[Any], nodes: Mapping[str, Any]) -> list[Topic]:
    topics: list[Topic] = []
    for position, topic in enumerate(raw_topics):
        where = f"Lộ trình {role}, chủ đề thứ {position}"
        if not isinstance(topic, dict):
            raise ValueError(f"{where}: phải là object.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
        title, choose_one, codes = topic.get("title"), topic.get("choose_one"), topic.get("skills")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"{where}: 'title' phải là chuỗi không rỗng.")
        if not isinstance(choose_one, bool):
            raise ValueError(f"{where} '{title}': 'choose_one' phải là bool.")  # noqa: TRY004 - ValueError là hợp đồng của load_paths
        if not isinstance(codes, list) or not all(isinstance(code, str) for code in codes):
            raise ValueError(f"{where} '{title}': 'skills' phải là list chuỗi.")
        for code in codes:
            if code not in nodes:
                raise ValueError(f"Lộ trình {role}: chủ đề '{title}' có kỹ năng {code} nhưng không có nút.")
        topics.append(Topic(title, choose_one, tuple(codes)))
    return topics


def not_ready(*, role: str, level: str, have: Collection[str], entry_cell_id: str) -> LearningPathData:
    return LearningPathData(
        role=role, level=level, status=PathStatus.NOT_READY, cell_id=None, entry_cell_id=entry_cell_id,
        stages=[], current_stage=None, have_on_path=0, path_size=0, have_ignored=sorted(set(have)),
    )  # fmt: skip


def ready(
    *,
    role: str,
    level: str,
    have: Collection[str],
    path: RolePath,
    rates: SkillRatesData,
    raw_rates: Mapping[str, float],
    entry_cell_id: str,
) -> LearningPathData | None:
    """Lộ trình ghép với `rates` (response `skill-rates` cùng vai trò, cấp) và tỷ lệ mọi kỹ năng của cùng ô.

    `None` khi không nút nào của lộ trình có số ở ô này.
    """
    graph, cell_id = path.nodes, rates.cell_id
    hidden = rates.core_size is None  # không tập nào đủ mẫu: mọi tỷ lệ bị ẩn
    shown = {row.skill: row for row in rates.rows}
    selected: set[str] = set()
    todo = list(graph) if hidden else [code for code in graph if code in shown]
    while todo:
        code = todo.pop()
        if code not in selected:
            selected.add(code)
            todo.extend(graph[code]["requires"])
    if not selected or not (hidden or selected <= set(raw_rates)):
        return None
    stats: dict[str, Stat] = {}
    groups: dict[str, str | None] = {}
    for code in selected:
        if hidden:
            stats[code] = Stat(
                value=None, kind=MeasureKind.SKILL_RATE, display=DisplayState.NULL_DATA, cell_id=cell_id
            )
            groups[code] = None
        elif code in shown:
            stats[code], groups[code] = shown[code].rate, shown[code].group
        else:
            stats[code] = Stat(
                value=raw_rates[code], kind=MeasureKind.SKILL_RATE, display=rates.rows[0].rate.display, cell_id=cell_id
            )
            groups[code] = _COMPANY_SPECIFIC
    nodes = {code: node for code, node in graph.items() if code in selected}
    stages = build_stages(path.topics, nodes, stats, groups)
    out, current, have_on_path, path_size, ignored = apply_have(stages, set(have))
    return LearningPathData(
        role=role, level=level, status=PathStatus.READY, cell_id=cell_id, entry_cell_id=entry_cell_id,
        stages=out, current_stage=current, have_on_path=have_on_path, path_size=path_size, have_ignored=ignored,
    )  # fmt: skip
