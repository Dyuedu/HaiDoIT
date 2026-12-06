import json
from pathlib import Path

import pipeline

from haido_core.crawl import base


def test_dat8_pipeline_runs_core_modules() -> None:
    assert all(item["module"].startswith("haido_core.crawl.") for item in pipeline.SOURCES.values())


def test_ad21_jsonl_is_redacted_before_first_write(tmp_path: Path, capsys) -> None:
    target = tmp_path / "itnavi.jsonl"
    base.write_jsonl(target, [{
        "job_url": "https://example.invalid/1", "site": "itnavi",
        "title": "Backend Java",
        "description": "Gửi tới demo@example.invalid hoặc 0912345678.",
    }])
    written = target.read_text(encoding="utf-8")
    assert "demo@example.invalid" not in written
    assert "0912345678" not in written
    assert json.loads(written)["title"] == "Backend Java"
    log = capsys.readouterr().out
    assert "email" in log and "phone" in log and "demo@example.invalid" not in log
