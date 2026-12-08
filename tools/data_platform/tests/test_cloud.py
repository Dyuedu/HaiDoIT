import pytest

from tools.data_platform.cloud import qualified_table, raw_merge_sql


def test_merge_is_keyed_and_identifiers_cannot_inject_sql():
    sql = raw_merge_sql("my-project.raw.events", "my-project.raw.stage")
    assert "T.event_id = S.event_id" in sql
    assert "WHEN NOT MATCHED" in sql
    for bad in ["a.b; DROP TABLE x", "a.b.c.d", "`a.b.c`"]:
        with pytest.raises(ValueError):
            qualified_table(bad)
