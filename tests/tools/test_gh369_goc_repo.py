"""#369 — gốc repo chỉ còn thư mục của sản phẩm; không còn chỗ nào trỏ tới đường dẫn cũ."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_ROOT = {"config", "deploy", "docs", "haido_api", "haido_core", "scraper", "specs", "tests", "tools", "web"}
# Nhật ký spec giữ đường dẫn cũ (tag archive/bmad giữ được link); dữ liệu cào không phải mã.
SKIP_PREFIXES = ("specs/", "scraper/data/", "_bmad-output/")
SKIP_FILES = {"web/package-lock.json", "tests/tools/test_gh369_goc_repo.py"}


def _tracked() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def _text_files() -> list[tuple[str, str]]:
    files = []
    for path in _tracked():
        if path.startswith(SKIP_PREFIXES) or path in SKIP_FILES:
            continue
        full = ROOT / path
        if not full.is_file():
            continue
        try:
            files.append((path, full.read_text(encoding="utf-8")))
        except UnicodeDecodeError:
            continue
    return files


def test_gh369_goc_chi_con_muoi_thu_muc() -> None:
    top = {p.split("/", 1)[0] for p in _tracked() if "/" in p}
    assert {d for d in top if not d.startswith(".")} == EXPECTED_ROOT


def test_gh369_bmad_output_chi_con_link_toi_tag() -> None:
    bad = []
    for path, text in _text_files():
        for m in re.finditer(r"_bmad-output", text):
            if not text[max(0, m.start() - 40):m.start()].endswith("archive/bmad/"):
                bad.append(path)
    assert bad == []


def test_gh369_khong_con_haido_pipeline_va_loadtest_o_goc() -> None:
    bad = []
    for path, text in _text_files():
        if "haido_pipeline" in text:
            bad.append(f"{path}: haido_pipeline")
        if re.search(r"(?<![\w/])loadtest/", text):
            bad.append(f"{path}: loadtest/")
        if re.search(r'(?<!"tools" / )"loadtest" / ', text):
            bad.append(f'{path}: "loadtest" /')
    assert bad == []


def test_gh369_dod_va_design_o_docs() -> None:
    for rel in ("docs/DOD.md", "docs/design/DESIGN.md", "docs/design/EXPERIENCE.md"):
        assert (ROOT / rel).is_file(), rel
    template = (ROOT / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    assert "](../docs/DOD.md)" in template
