"""Tương thích với lệnh và import crawler cũ; triển khai ở haido_core."""

import sys
from importlib import import_module
from runpy import run_module

_MODULE = "haido_core.crawl.browser_polite"

if __name__ == "__main__":
    run_module(_MODULE, run_name="__main__")
else:
    sys.modules[__name__] = import_module(_MODULE)
