import json
from unittest.mock import MagicMock

from google.api_core.exceptions import Conflict

from tools.data_platform.bronze import commit_batch
from tools.data_platform.cloud import load_raw
from tools.data_platform.store import LocalStore
from tools.data_platform.tests.test_batches import batch


def test_raw_load_recovers_lost_job_response_and_preserves_listing(tmp_path):
    store = LocalStore(tmp_path)
    key = commit_batch(
        store,
        batch(),
        {
            "job_urls": ["https://zalo.example/a"],
            "listing_complete": False,
            "unresolved": 1,
            "error": "partial",
        },
    )
    client = MagicMock()
    client.load_table_from_file.side_effect = Conflict(
        "response lost, job already exists"
    )
    result = load_raw(store, key, "test-project", "raw", client=client)
    assert result["rows"] == 1
    client.get_job.assert_called_once()
    client.get_job.return_value.result.assert_called_once()
    created = client.create_table.call_args_list[0].args[0]
    assert created.time_partitioning.field == "snapshot_date"
    raw_sql = client.query.call_args_list[0].args[0]
    assert "T.event_id = S.event_id" in raw_sql
    parameters = client.query.call_args_list[-1].kwargs["job_config"].query_parameters
    listing = json.loads(next(p.value for p in parameters if p.name == "listing_json"))
    assert listing["listing_complete"] is False


def test_manifest_is_only_visible_after_both_objects_commit(tmp_path):
    class Interrupted(LocalStore):
        fail = True

        def put(self, key, data):
            if self.fail and key.endswith("/listings.parquet"):
                self.fail = False
                raise OSError("injected upload interruption")
            return super().put(key, data)

    store = Interrupted(tmp_path)
    listing = {"job_urls": [], "listing_complete": False, "unresolved": 0}
    import pytest

    with pytest.raises(OSError):
        commit_batch(store, batch(), listing)
    assert store.list("bronze") == []
    assert commit_batch(store, batch(), listing) in store.list("bronze")


def test_silver_cannot_change_payload_while_retaining_event_identity():
    import pytest

    from tools.data_platform.jobs import validate_silver

    original = batch()
    validate_silver(original, original)
    with pytest.raises(ValueError, match="envelope"):
        validate_silver([dict(original[0], payload="{}")], original)
