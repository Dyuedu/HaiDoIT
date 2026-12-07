from datetime import date, timedelta
from pathlib import Path

import pytest

from deploy import backup


def test_fr45_snapshot_retention_keeps_fourteen_newest_verified_objects(monkeypatch, tmp_path: Path) -> None:
    day = date(2026, 12, 6)
    objects = {
        f"haidoit/warehouse/{day - timedelta(days=age)}.dump": {"Metadata": {"sha256": "ok"}, "ContentLength": 3}
        for age in range(1, 17)
    }
    deleted = []
    ops = backup.S3Backup("test-offsite-bucket")
    monkeypatch.setattr(backup, "_dump", lambda path, *_: path.write_bytes(b"abc"))
    monkeypatch.setattr(ops, "list_keys", lambda _prefix: sorted(objects))
    monkeypatch.setattr(ops, "head", objects.get)
    monkeypatch.setattr(ops, "upload", lambda key, path, checksum: objects.update({
        key: {"Metadata": {"sha256": checksum}, "ContentLength": path.stat().st_size},
    }))
    monkeypatch.setattr(ops, "delete", lambda key: (deleted.append(key), objects.pop(key)))
    result = backup.run_backup(ops, "warehouse", day, temp_dir=tmp_path)
    assert result.endswith("/2026-12-06.dump")
    assert len(objects) == 14
    assert deleted == [f"haidoit/warehouse/{day - timedelta(days=age)}.dump" for age in (14, 15, 16)]
    assert not list(tmp_path.iterdir())


def test_fr45_failed_upload_verification_preserves_previous_backups(monkeypatch, tmp_path: Path) -> None:
    ops = backup.S3Backup("test-offsite-bucket")
    monkeypatch.setattr(backup, "_dump", lambda path, *_: path.write_bytes(b"abc"))
    monkeypatch.setattr(ops, "head", lambda _key: None)
    monkeypatch.setattr(ops, "upload", lambda *_: None)
    monkeypatch.setattr(ops, "delete", lambda _key: pytest.fail("Never prune on a failed upload"))
    with pytest.raises(backup.BackupError, match="checksum"):
        backup.run_backup(ops, "warehouse", date(2026, 12, 6), temp_dir=tmp_path)
    assert not list(tmp_path.iterdir())
