"""Tương thích CLI và import cũ; bộ lọc dữ liệu nằm trong haido_core."""

import sys
from pathlib import Path

_repo = Path(__file__).resolve().parents[1]
if (_repo / "haido_core").is_dir() and str(_repo) not in sys.path:
    sys.path.insert(0, str(_repo))

from haido_core.crawl import redact as _redact  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(_redact.main())
else:
    sys.modules[__name__] = _redact
