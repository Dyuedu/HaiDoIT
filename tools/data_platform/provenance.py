"""Archive non-secret rules and a platform-independent digest of processing code."""

import json
import os
from dataclasses import asdict
from pathlib import Path

from tools.data_platform.contracts import digest


def configuration(rules, classify_version, vocab_version):
    root = Path(__file__).resolve().parents[2]
    paths = [
        *sorted((root / "config").glob("*.toml")),
        root / "haido_core/vocab/skills_seed.json",
    ]
    files = {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in paths
    }
    code_paths = [
        *sorted((root / "haido_core").rglob("*.py")),
        *sorted((root / "tools/data_platform").glob("*.py")),
        *sorted((root / "tools/data_platform/dbt").rglob("*.sql")),
    ]
    code = {
        path.relative_to(root).as_posix(): digest(path.read_text(encoding="utf-8"))
        for path in code_paths
    }
    return {
        "revision": os.environ.get("HAIDO_CODE_REVISION", "workspace"),
        "code_digest": digest(code),
        "config_files": files,
        "config_digest": digest(files),
        "classify_version": classify_version,
        "vocab_version": vocab_version,
        "effective_rules": json.loads(
            json.dumps(asdict(rules), default=lambda value: value.isoformat())
        ),
    }
