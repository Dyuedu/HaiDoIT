"""Kiểm toàn bộ vai trò cụ thể có nội dung lộ trình đã biên soạn."""

from haido_api.stat_path import load_paths
from haido_core.config import load_rules


def test_advisor_covers_all_specific_roles() -> None:
    paths = load_paths()
    assert set(paths) == set(load_rules().roles) - {"other"}
    for path in paths.values():
        assert len(path.topics) >= 3
        assert all(r["url"].startswith("https://") for node in path.nodes.values() for r in node["resources"])
