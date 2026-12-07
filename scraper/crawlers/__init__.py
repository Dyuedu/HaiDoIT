"""Tương thích khi chạy trực tiếp trong thư mục scraper."""

import sys
from pathlib import Path

_repo = Path(__file__).resolve().parents[2]
if (_repo / "haido_core").is_dir() and str(_repo) not in sys.path:
    sys.path.insert(0, str(_repo))
