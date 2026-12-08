#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Mười cổng kiến trúc của AD-24 — chặn merge.

Mỗi cổng là một hàm có tên chứa mã AD hoặc FR, đúng yêu cầu của AD-24.

Ba trạng thái:
  PASS      cổng chạy và không thấy vi phạm
  BO QUA   phần mã mà cổng canh chưa tồn tại — cổng tự bật khi mã xuất hiện
  FAIL     có vi phạm, thoát mã 1

Chạy tay:   python tools/gates/check_gates.py
Nghiêm ngặt: python tools/gates/check_gates.py --require AD-1 AD-2 AD-25
             (những cổng nêu tên mà còn BO QUA cũng tính là FAIL)
"""
from __future__ import annotations

import argparse
import ast
import datetime
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PASS, SKIP, FAIL = "PASS", "SKIP", "FAIL"
RESULTS: list[tuple[str, str, str, list[str]]] = []


def gate(code: str, name: str):
    def deco(fn):
        def run():
            try:
                status, detail, hits = fn()
            except Exception as exc:  # cổng hỏng thì báo, không nuốt
                status, detail, hits = FAIL, "gate crashed: %r" % (exc,), []
            RESULTS.append((code, name, status, hits if hits else [detail]))
            return status, detail, hits
        run.__name__ = fn.__name__
        return run
    return deco


def py_files(*dirs: str) -> list[Path]:
    out: list[Path] = []
    for d in dirs:
        p = ROOT / d
        if p.is_dir():
            out += [f for f in p.rglob("*.py") if "__pycache__" not in f.parts]
    return out


def any_dir(*dirs: str) -> bool:
    return any((ROOT / d).is_dir() for d in dirs)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except Exception:
        return ""


def scan(files, pattern, flags=0):
    rx = re.compile(pattern, flags)
    hits = []
    for f in files:
        for i, line in enumerate(read(f).splitlines(), 1):
            if rx.search(line):
                hits.append("%s:%d: %s" % (f.relative_to(ROOT).as_posix(), i, line.strip()[:90]))
    return hits


# ---------------------------------------------------------------- AD-1
@gate("AD-1", "Dependency direction not inverted")
def gate_ad1_huong_phu_thuoc():
    checks = [
        ("haido_core/domain", r"^\s*(from|import)\s+(sqlalchemy|dagster|fastapi|psycopg|alembic)\b",
         "domain pulls in infrastructure"),
        ("haido_core/domain", r"^\s*(from\s+haido_core\.(db|steps)\b|from\s+haido_core\s+import\s+.*\b(db|steps)\b|import\s+haido_core\.(db|steps)\b|from\s+\.{2,}\s*import\s+.*\b(db|steps)\b|from\s+\.{2,}(db|steps)\b)",
         "domain imports outer core (db/steps)"),
        ("haido_core/steps", r"^\s*(from|import)\s+dagster\b", "steps imports Dagster"),
        ("haido_core", r"^\s*(from|import)\s+haido_api\b", "core imports api"),
        ("haido_api", r"^\s*(from|import)\s+dagster\b", "api imports an orchestrator"),
    ]
    web_dir = ROOT / "web"
    web_present = web_dir.is_dir()
    present = [d for d, _, _ in checks if (ROOT / d).is_dir()]
    if not present and not web_present:
        return SKIP, "haido_core/, haido_api/, and web/ not present yet", []
    hits = []
    for d, pat, why in checks:
        for h in scan(py_files(d), pat, re.M):
            hits.append("%s — %s" % (why, h))

    # Kiểm tra web/ không có chuỗi kết nối Postgres
    if web_present:
        web_files = [
            f for f in web_dir.rglob("*")
            if f.is_file() and "node_modules" not in f.parts and ".next" not in f.parts
        ]
        pg_conn_rx = re.compile(r"postgres(ql(\+psycopg)?)?://", re.I)
        for f in web_files:
            try:
                txt = f.read_text(encoding="utf-8", errors="ignore")
                for i, line in enumerate(txt.splitlines(), 1):
                    if pg_conn_rx.search(line):
                        hits.append("web contains postgres connection string — %s:%d" % (
                            f.relative_to(ROOT).as_posix(), i
                        ))
            except Exception:
                hits.append("unreadable file in web/ — %s" % f.relative_to(ROOT).as_posix())

        # Kiểm tra web/package.json không có driver pg / postgres
        pkg_json = web_dir / "package.json"
        if pkg_json.is_file():
            try:
                import json
                data = json.loads(pkg_json.read_text(encoding="utf-8"))
                if not isinstance(data, dict):
                    hits.append("web/package.json is unparsable JSON (not an object) — %s" % (
                        pkg_json.relative_to(ROOT).as_posix()
                    ))
                else:
                    deps = {}
                    deps.update(data.get("dependencies", {}))
                    deps.update(data.get("devDependencies", {}))
                    deps.update(data.get("peerDependencies", {}))
                    deps.update(data.get("optionalDependencies", {}))
                    for driver in ("pg", "postgres"):
                        if driver in deps:
                            hits.append("web/package.json has postgres driver dependency: %s — %s" % (
                                driver, pkg_json.relative_to(ROOT).as_posix()
                            ))
            except Exception as exc:
                hits.append("web/package.json is unparsable JSON: %s — %s" % (
                    exc, pkg_json.relative_to(ROOT).as_posix()
                ))

    return (FAIL if hits else PASS), "%d directories watched%s" % (
        len(present), " (including web/)" if web_present else ""
    ), hits


# ---------------------------------------------------------------- AD-2
# Tên hàm là hợp đồng SPEC-REG-03. Đổi tên thì sửa registry và cổng trong cùng PR.
AD2_FUNCTIONS = (
    "map_mentions",
    "select_cell",
    "population",
    "group_skills",
    "percentiles",
    "classify",
    "match_postings",
    "order_path",
)
AD2_KEYWORDS = (
    "mapping",
    "chọn ô",
    "dân số",
    "nhóm kỹ năng",
    "phân vị",
    "phân loại",
    "so khớp",
    "xếp thứ tự",
)
_AD2_SKIP_DIRS = frozenset({
    "tests",
    "tools",
    ".claude",
    "_bmad",
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
})


def _ad2_is_protocol(node: ast.ClassDef) -> bool:
    for base in node.bases:
        if isinstance(base, ast.Name) and base.id == "Protocol":
            return True
        if isinstance(base, ast.Attribute) and base.attr == "Protocol":
            return True
    return False


def ad2_duplicate_hits(root: Path) -> list[str]:
    """Chỗ chữ ký thừa, chữ ký thiếu, hoặc thân hàm thứ hai. Nhận root để test."""
    protocols: dict[str, list[str]] = {name: [] for name in AD2_FUNCTIONS}
    concretes: dict[str, list[str]] = {name: [] for name in AD2_FUNCTIONS}
    hits: list[str] = []
    for path in root.rglob("*.py"):
        if any(part in _AD2_SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(read(path), filename=rel)
        except SyntaxError as exc:
            hits.append("%s: không parse được (%s)" % (rel, exc.msg))
            continue
        parents = {child: node for node in ast.walk(tree) for child in ast.iter_child_nodes(node)}
        for node in ast.walk(tree):
            if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            if node.name not in protocols:
                continue
            parent = parents.get(node)
            kind = "concrete"
            if isinstance(parent, ast.ClassDef) and _ad2_is_protocol(parent):
                kind = "protocol"
            where = "%s:%d: %s %s" % (rel, node.lineno, kind, node.name)
            if kind == "protocol" and rel.startswith("haido_core/domain/"):
                protocols[node.name].append(where)
            else:
                concretes[node.name].append(where)
    domain = "haido_core/domain/"
    for name in AD2_FUNCTIONS:
        signed = protocols[name]
        if len(signed) != 1:
            hits.append("%s: cần đúng một Protocol trong domain/, thấy %d" % (name, len(signed)))
        outside = [item for item in concretes[name] if not item.startswith(domain)]
        inside = [item for item in concretes[name] if item.startswith(domain)]
        hits.extend(outside)
        if len(inside) > 1:
            hits.append("%s: hơn một thân hàm trong domain/" % name)
            hits.extend(inside)
    return hits


def ad2_status(root: Path) -> tuple[str, str, list[str]]:
    """PASS / SKIP / FAIL của AD-2 trên một cây thư mục."""
    reg = root / "haido_core" / "domain" / "REGISTRY.md"
    if not reg.exists():
        return SKIP, "haido_core/domain/REGISTRY.md not present yet", []
    txt = read(reg)
    missing = [n for n in AD2_KEYWORDS if n.lower() not in txt.lower()]
    if missing:
        return FAIL, "REGISTRY.md is missing operations", ["missing: " + ", ".join(missing)]
    hits = ad2_duplicate_hits(root)
    if hits:
        return FAIL, "registry is not closed", hits
    return PASS, "all eight operations declared", []


@gate("AD-2", "Registry closed over eight operations")
def gate_ad2_registry_dong():
    return ad2_status(ROOT)


# ---------------------------------------------------------------- AD-7
@gate("AD-7", "API must not aggregate over job_* tables")
def gate_ad7_khong_tong_hop_tren_job():
    if not (ROOT / "haido_api").is_dir():
        return SKIP, "haido_api/ not present yet", []
    table_rx = re.compile(r"\bjob_(postings|observations)\b", re.I)
    agg_rx = re.compile(r"(?i)\b(group\s+by|avg\s*\(|count\s*\(|percentile)")
    job_rx = re.compile(r"\bjob_\w*", re.I)
    hits = []
    for f in py_files("haido_api"):
        for i, line in enumerate(read(f).splitlines(), 1):
            if table_rx.search(line):
                hits.append("%s:%d: forbidden reference to job table" % (f.relative_to(ROOT).as_posix(), i))
            elif agg_rx.search(line) and job_rx.search(line):
                hits.append("%s:%d: forbidden aggregation over job_*" % (f.relative_to(ROOT).as_posix(), i))
    return (FAIL if hits else PASS), "scanned haido_api/", hits


# ---------------------------------------------------------------- AD-17
@gate("AD-17", "Envelope meta shape")
def gate_ad17_hinh_dang_meta():
    dom = ROOT / "haido_core" / "domain"
    if not dom.is_dir():
        return SKIP, "haido_core/domain/ not present yet", []
    need = ["snapshot_date", "snapshot_status", "sources", "sources_failed",
            "thresholds", "coverage_notes", "n_by_measure", "insufficient_by_measure"]
    blob = "\n".join(read(f) for f in py_files("haido_core/domain"))
    if "class Envelope" not in blob and "Envelope" not in blob:
        return FAIL, "no Envelope model found in domain/", []
    missing = [n for n in need if n not in blob]
    return (FAIL if missing else PASS), "Envelope model", (["missing fields: " + ", ".join(missing)] if missing else [])


# ---------------------------------------------------------------- AD-23
@gate("AD-23", "localStorage uses a closed key list")
def gate_ad23_khoa_dong():
    web = ROOT / "web"
    if not web.is_dir():
        return SKIP, "web/ not present yet", []
    files = [f for f in web.rglob("*.ts") if "node_modules" not in f.parts]
    files += [f for f in web.rglob("*.tsx") if "node_modules" not in f.parts]
    allow = re.compile(r"storage|haido-keys", re.I)
    hits = [h for h in scan(files, r"localStorage\.(get|set|remove)Item")
            if not allow.search(h.split(":")[0])]
    return (FAIL if hits else PASS), "localStorage calls outside the closed-key module", hits


# ---------------------------------------------------------------- FR-25/31/47
@gate("FR-25/31/47", "Banned wording")
def gate_fr_cau_chu_bi_cam():
    targets = [d for d in ("web", "haido_core", "haido_api") if (ROOT / d).is_dir()]
    if not targets:
        return SKIP, "product source not present yet", []
    banned = [
        "đừng học",
        "bỏ qua một kỹ năng",
        "lừa đảo",
        "tin giả",
        "tin ma",
        "tuân thủ đầy đủ điều khoản của mọi nguồn",
        "mọi dữ liệu đều đã được cấp phép",
    ]
    files = []
    for d in targets:
        for f in (ROOT / d).rglob("*"):
            if not f.is_file():
                continue
            if any(p in f.parts for p in ("node_modules", ".next", "tests", "__pycache__")):
                continue
            if f.name.endswith(".test.ts") or f.name.endswith(".test.tsx"):
                continue
            if f.suffix in {".py", ".ts", ".tsx", ".md", ".json"}:
                files.append(f)

    banned_rxs = [re.compile(re.escape(b), re.I) for b in banned]
    hits = []
    for f in files:
        txt = read(f)
        for i, line in enumerate(txt.splitlines(), 1):
            for rx in banned_rxs:
                if rx.search(line):
                    hits.append("%s:%d: %s" % (f.relative_to(ROOT).as_posix(), i, line.strip()[:90]))
    return (FAIL if hits else PASS), "%d files scanned" % len(files), hits


def _deferral(code: str) -> tuple[tuple[str, str, list[str]] | None, str, str]:
    """Đọc mục `code` của sổ hoãn: (kết quả FAIL nếu sổ hỏng hoặc quá hạn, issue, hạn)."""
    ledger_path = ROOT / "tools" / "gates" / "deferred.json"
    if not ledger_path.is_file():
        return (FAIL, "tools/gates/deferred.json missing; cannot defer %s" % code, ["missing deferred.json"]), "", ""
    try:
        data = json.loads(ledger_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return (FAIL, "deferred.json unparsable: %s" % exc, [str(exc)]), "", ""

    entry = data.get(code)
    if not isinstance(entry, dict):
        return (FAIL, "%s missing from deferred.json" % code, ["%s not found in deferred.json" % code]), "", ""

    issue = entry.get("issue")
    if not isinstance(issue, str) or not (issue.startswith("http://") or issue.startswith("https://")):
        return (FAIL, "%s has invalid issue URL: %r" % (code, issue), ["invalid issue URL for %s" % code]), "", ""

    due = entry.get("due")
    if not isinstance(due, str):
        return (FAIL, "%s missing due date" % code, ["missing due date for %s" % code]), "", ""

    try:
        due_date = datetime.date.fromisoformat(due)
    except ValueError:
        return (FAIL, "%s has invalid due date format: %r" % (code, due), ["invalid due date"]), "", ""

    today = datetime.date.today()
    if today > due_date:
        return (FAIL, "%s deferred deadline expired on %s" % (code, due), ["gate %s expired on %s" % (code, due)]), "", ""

    return None, issue, due


def check_deferred(code: str) -> tuple[str, str, list[str]]:
    failure, issue, due = _deferral(code)
    if failure is not None:
        return failure
    return SKIP, "code not present yet; deferred until %s (%s)" % (due, issue), []


# ---------------------------------------------------------------- FR-24
@gate("FR-24", "Blurbs contain no numbers")
def gate_fr24_loi_dan_khong_so():
    # Một quy tắc duy nhất: haido_core/vocab/prepared_text.py (cùng quy tắc test FR-23 dùng). Module chỉ cần stdlib.
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    try:
        from haido_core.vocab.prepared_text import prepared_text_problems
    finally:
        sys.path.pop(0)

    blurbs = ROOT / "haido_core" / "vocab" / "blurbs"
    # Lộ trình giả (#212) và nội dung lộ trình thật (#216): cùng hình, cùng luật.
    api = ROOT / "haido_api"
    fixtures = [
        f
        for f in (api / "fixtures" / "fake_learning_path.json", api / "content" / "learning_path.json")
        if f.is_file()
    ]
    if not blurbs.is_dir() and not fixtures:
        return check_deferred("FR-24")

    hits: list[str] = []
    where_scanned: list[str] = []
    count = 0
    if blurbs.is_dir():
        where_scanned.append("haido_core/vocab/blurbs")
        for f in sorted(blurbs.rglob("*")):
            if not f.is_file():
                continue
            rel = f.relative_to(ROOT).as_posix()
            try:
                text = f.read_bytes().decode("utf-8")  # chặt: không dùng read() vì nó nuốt lỗi
            except (OSError, UnicodeDecodeError) as exc:
                hits.append("%s: cannot read as UTF-8: %r" % (rel, exc))
                continue
            count += 1
            line_hit = False
            for i, line in enumerate(text.splitlines(), 1):
                problems = prepared_text_problems(line)
                if problems:
                    line_hit = True
                    hits.append("%s:%d: %s: %s" % (rel, i, "; ".join(problems), line.strip()[:90]))
            if not line_hit:
                # Cụm chữ vắt qua nhiều dòng ("phần" / "trăm"): quét cả tệp, báo dòng bắt đầu cụm.
                whole = prepared_text_problems(text)
                if whole:
                    norm = unicodedata.normalize("NFKC", text).casefold()
                    m = re.search(r"phần\s+trăm", norm)
                    line_no = norm.count("\n", 0, m.start()) + 1 if m else 1
                    hits.append("%s:%d: %s" % (rel, line_no, "; ".join(whole)))
    # Lời dẫn đang hiện ra hôm nay: blurb và resources[].title của lộ trình giả (#138, quyết định 2026-11-16).
    for fixture in fixtures:
        where_scanned.append(fixture.relative_to(ROOT).as_posix())
        fx_hits, fx_count = _fr24_scan_fixture(fixture, prepared_text_problems)
        hits += fx_hits
        count += fx_count
    detail = "scanned %d texts in %s" % (count, ", ".join(where_scanned))
    if count == 0:
        hits.append("scanned 0 texts: an empty scan is not a pass")
    return (FAIL if hits else PASS), detail, hits


_FR24_KEYS = {
    "top": {"_note", "resource_domains", "roles"},
    "role": {"skills", "topics"},
    "topic": {"title", "choose_one", "skills"},
    "node": {"skill", "requires", "foundation", "blurb", "resources"},
    "resource": {"title", "url", "kind", "cost"},
}


def _fr24_scan_fixture(fixture: Path, prepared_text_problems) -> tuple[list[str], int]:
    """Quét blurb, resources[].title và tên chủ đề; khóa lạ hay kiểu sai là lỗi, để trường chữ mới không lọt qua cổng."""
    name = fixture.name
    try:
        data = json.loads(fixture.read_bytes().decode("utf-8"))
    except (OSError, ValueError) as exc:  # UnicodeDecodeError là ValueError
        return ["%s: unreadable: %r" % (name, exc)], 0
    hits: list[str] = []
    count = 0

    def unknown(obj: dict, kind: str, where: str) -> None:
        for key in sorted(set(obj) - _FR24_KEYS[kind], key=str):
            hits.append("%s: %s: unknown key %r (new prose field must be added to the gate)" % (name, where, key))

    if not isinstance(data, dict) or not isinstance(data.get("roles"), dict):
        return ["%s: top level must be an object with a 'roles' object" % name], 0
    unknown(data, "top", "top level")
    for role, entry in data["roles"].items():
        if not isinstance(entry, dict) or not isinstance(entry.get("skills"), list):
            hits.append("%s: %s: must be an object with a 'skills' list" % (name, role))
            continue
        unknown(entry, "role", role)
        topics = entry.get("topics", [])
        if not isinstance(topics, list):
            hits.append("%s: %s.topics: must be a list" % (name, role))
            topics = []
        for idx, topic in enumerate(topics):
            label = "%s.topics[%d]" % (role, idx)
            if not isinstance(topic, dict):
                hits.append("%s: %s: must be an object" % (name, label))
                continue
            unknown(topic, "topic", label)
            title = topic.get("title")
            if not isinstance(title, str):
                hits.append("%s: %s.title: missing or not a string (%s)" % (name, label, type(title).__name__))
                continue
            count += 1
            problems = prepared_text_problems(title)
            if problems:
                hits.append("%s: %s.title: %s: %s" % (name, label, "; ".join(problems), title.strip()[:90]))
        for idx, node in enumerate(entry["skills"]):
            if not isinstance(node, dict):
                hits.append("%s: %s.skills[%d]: must be an object" % (name, role, idx))
                continue
            skill = node.get("skill")
            label = "%s.%s" % (role, skill if isinstance(skill, str) else "skills[%d]" % idx)
            unknown(node, "node", label)
            resources = node.get("resources")
            if resources is not None and not isinstance(resources, list):
                hits.append("%s: %s.resources: must be a list" % (name, label))
                resources = None
            texts: list[tuple[str, object]] = [("blurb", node.get("blurb"))]
            for r_idx, resource in enumerate(resources or []):
                r_label = "resources[%d]" % r_idx
                if not isinstance(resource, dict):
                    hits.append("%s: %s.%s: must be an object" % (name, label, r_label))
                    continue
                unknown(resource, "resource", "%s.%s" % (label, r_label))
                texts.append((r_label + ".title", resource.get("title")))
            for field, text in texts:
                if not isinstance(text, str):
                    hits.append("%s: %s.%s: missing or not a string (%s)" % (name, label, field, type(text).__name__))
                    continue
                count += 1
                problems = prepared_text_problems(text)
                if problems:
                    hits.append("%s: %s.%s: %s: %s" % (name, label, field, "; ".join(problems), text.strip()[:90]))
    return hits, count


# ---------------------------------------------------------------- FR-22
# Đồ thị mẫu cho cổng: hòa chặng, nhóm, tỷ lệ để tầng 4 (mã A-Z) quyết định; `helm` khai báo chặng 1
# nhưng cạnh kubernetes -> helm bắt nó đứng sau; `unused` không phải khoảng trống hay tổ tiên.
# (mã, chặng, nhóm, tỷ lệ)
FR22_SKILLS = [
    ("git", 1, "core", 0.90), ("linux", 1, "core", 0.90), ("python", 1, "core", 0.95),
    ("sql", 1, "common", 0.70), ("http", 2, "core", 0.80), ("rest", 2, "core", 0.80),
    ("ci", 2, "common", 0.85), ("docker", 2, "common", 0.85), ("postgres", 3, "core", 0.75),
    ("kubernetes", 3, "rare", 0.20), ("helm", 1, "rare", 0.10), ("unused", 1, "core", 0.99),
]
FR22_EDGES = [
    ("git", "ci"), ("linux", "docker"), ("docker", "kubernetes"), ("ci", "kubernetes"),
    ("sql", "postgres"), ("python", "http"), ("http", "rest"), ("kubernetes", "helm"),
]
FR22_GAPS = ["kubernetes", "postgres", "rest", "helm"]
FR22_EXPECTED = ["python", "git", "linux", "sql", "http", "rest", "ci", "docker", "postgres", "kubernetes", "helm"]
FR22_SHUFFLES = 20
# Câu nhắc hoãn trong chi tiết của cổng PASS; `main()` in dòng chi tiết nào chứa nó.
DEFERRED_NOTE = "still deferred"

# Chạy trong tiến trình con (PYTHONHASHSEED khác nhau). Đọc đồ thị mẫu từ stdin, in JSON.
FR22_PROBE = r"""
import json, random, sys
from haido_core.domain import path_order
from haido_core.domain.registry import GraphEdge, PathRequest, PathSkill, SkillBand

fx = json.load(sys.stdin)

def build(gaps, edges, skills):
    return PathRequest(
        gaps=tuple(gaps),
        edges=tuple(GraphEdge(a, b) for a, b in edges),
        skills=tuple(PathSkill(s, st, SkillBand(b), r) for s, st, b, r in skills),
    )

# Phép 8 là class `PathOrderer`; chấp nhận thêm hàm `order_path` ở mức module.
order_path = path_order.PathOrderer().order_path if hasattr(path_order, "PathOrderer") else path_order.order_path

def run(gaps, edges, skills):
    return list(order_path(build(gaps, edges, skills)))

out = {"base": run(fx["gaps"], fx["edges"], fx["skills"]), "shuffled": []}
variants = [(fx["gaps"][::-1], fx["edges"][::-1], fx["skills"][::-1])]
for seed in range(fx["shuffles"]):
    rng = random.Random(seed)
    g, e, s = list(fx["gaps"]), list(fx["edges"]), list(fx["skills"])
    rng.shuffle(g); rng.shuffle(e); rng.shuffle(s)
    variants.append((g, e, s))
for g, e, s in variants:
    out["shuffled"].append(run(g, e, s))
batch = order_path([build(fx["gaps"], fx["edges"], fx["skills"])] * 2)
out["batch"] = [list(x) for x in batch]
print(json.dumps(out))
"""


def _fr22_probe(hash_seed: str) -> tuple[dict | None, str]:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = hash_seed
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    # Tiến trình con trên Windows mặc định ghi stderr theo cp1252; ép UTF-8 để đọc lại được.
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT)
    payload = json.dumps({"gaps": FR22_GAPS, "edges": FR22_EDGES, "skills": FR22_SKILLS, "shuffles": FR22_SHUFFLES})
    try:
        done = subprocess.run(
            [sys.executable, "-c", FR22_PROBE], input=payload, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, cwd=str(ROOT), timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "PYTHONHASHSEED=%s: order_path timed out" % hash_seed
    if done.returncode != 0:
        tail = ((done.stderr or "").strip().splitlines() or ["no stderr"])[-1]
        return None, "PYTHONHASHSEED=%s: order_path crashed: %s" % (hash_seed, tail[:160])
    try:
        return json.loads(done.stdout or ""), ""
    except ValueError:
        return None, "PYTHONHASHSEED=%s: order_path printed unreadable output" % hash_seed


# Mức khớp của tin dán (#139 AC2, #234): `build_match` hai lần trên cùng đầu vào, và trên đầu vào có `posting_skills` và `have` xếp
# thứ tự khác, phải ra đúng cùng một `PostingMatch` (`level`, `groups`, `skills`, `cv_first`). Tỷ lệ lấy từ bản giả của cùng ô.
FR22_MATCH_POSTING = ["java", "sql", "spring_boot", "git", "docker", "mysql", "kafka", "linux", "python", "rest_api"]
FR22_MATCH_HAVE = ["java", "git", "docker", "python", "sql", "linux"]
FR22_MATCH_PROBE = r"""
import json, random, sys
from haido_api.fake_market import FakeMarket
from haido_api.posting_match import build_match

fx = json.load(sys.stdin)
rates = FakeMarket().skill_rates(role="backend", level="junior").data
weights = {"core": 3, "common": 2, "specific": 1}

def run(posting, have):
    return build_match(rates, list(posting), list(have), weights, "gate").model_dump(mode="json")

out = {"base": run(fx["posting"], fx["have"]), "again": run(fx["posting"], fx["have"]), "shuffled": []}
variants = [(fx["posting"][::-1], fx["have"][::-1]), (fx["posting"] + fx["posting"][:3], fx["have"] + fx["have"][:2])]
for seed in range(fx["shuffles"]):
    rng = random.Random(seed)
    p, h = list(fx["posting"]), list(fx["have"])
    rng.shuffle(p); rng.shuffle(h)
    variants.append((p, h))
for p, h in variants:
    out["shuffled"].append(run(p, h))
print(json.dumps(out, sort_keys=True))
"""


def _fr22_match_probe(hash_seed: str) -> tuple[dict | None, str]:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = hash_seed
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT)
    payload = json.dumps({"posting": FR22_MATCH_POSTING, "have": FR22_MATCH_HAVE, "shuffles": FR22_SHUFFLES})
    try:
        done = subprocess.run(
            [sys.executable, "-c", FR22_MATCH_PROBE], input=payload, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, cwd=str(ROOT), timeout=60, check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "PYTHONHASHSEED=%s: build_match timed out" % hash_seed
    if done.returncode != 0:
        tail = ((done.stderr or "").strip().splitlines() or ["no stderr"])[-1]
        return None, "PYTHONHASHSEED=%s: build_match crashed: %s" % (hash_seed, tail[:160])
    try:
        return json.loads(done.stdout or ""), ""
    except ValueError:
        return None, "PYTHONHASHSEED=%s: build_match printed unreadable output" % hash_seed


def _fr22_match_hits() -> list[str]:
    hits: list[str] = []
    runs: dict[str, dict] = {}
    for seed in ("0", "1"):
        result, problem = _fr22_match_probe(seed)
        if result is None:
            hits.append(problem)
        else:
            runs[seed] = result
    for seed, result in runs.items():
        base = result.get("base") or {}
        if base.get("status") != "ready" or not base.get("cv_first") or not base.get("groups") or not base.get("level"):
            hits.append("PYTHONHASHSEED=%s: match is not a ready match with level, groups and cv_first" % seed)
        if result.get("again") != base:
            hits.append("PYTHONHASHSEED=%s: build_match gave a different match on the same input" % seed)
        bad = sum(1 for other in result.get("shuffled", []) if other != base)
        if bad or not result.get("shuffled"):
            hits.append("PYTHONHASHSEED=%s: %d of %d reordered postings or profiles gave a different match"
                        % (seed, bad, len(result.get("shuffled", []))))
    if len(runs) == 2 and runs["0"] != runs["1"]:
        hits.append("match differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1")
    return hits


# Tín hiệu của tin dán và câu nhận định (#139 AC2, hạn 2026-12-13, xong 2026-12-08). Probe chạy ở hai tiến trình
# PYTHONHASHSEED 0 và 1; mỗi mục của FR22_SIGNAL_CASES tính hai lần trên cùng đầu vào, và một số mục tính thêm trên đầu vào
# tương đương nhưng xáo (thứ tự kỹ năng và hồ sơ, thứ tự khóa của câu trả lời model, thứ tự khóa của số đếm toàn cảnh).
# Câu nhận định của web (ghép từ cờ máy chủ) có test vitest riêng; cổng đòi file đó có mặt.
FR22_SIGNAL_CASES = (
    "posting_read_backend", "posting_read_fee", "posting_read_cloud", "posting_read_model", "posting_check", "market_overview",
)
FR22_WEB_TEST = "web/tests/gh139-tat-dinh-cau-nhan-dinh.test.ts"
FR22_SIGNAL_TEXTS = {
    "backend": (
        "Công ty Alpha Soft tuyển Backend Developer (Junior). Yêu cầu: 1 năm kinh nghiệm Java, Spring Boot, SQL, Git; "
        "biết Docker, MySQL là lợi thế; ưu tiên có Kafka, Linux và Quarkus. Lương 10-18 triệu. Gửi CV về hr@alphasoft.vn."
    ),
    "fee": (
        "Tuyển lập trình viên Java (Junior) làm việc tại nhà, thu nhập cao, không cần kinh nghiệm. Ứng viên đặt cọc 500.000đ "
        "phí hồ sơ để giữ chỗ. Liên hệ Zalo hoặc Telegram để nhận việc ngay, không nêu tên công ty."
    ),
    "cloud": (
        "Beta Cloud tuyển DevOps Engineer (Mid), nhánh Cloud. Yêu cầu: 3 năm kinh nghiệm AWS, Kubernetes, Docker, Terraform, "
        "Linux, CI/CD; ưu tiên có Pulumi. Lương thỏa thuận theo năng lực. Gửi CV về hr@betacloud.vn."
    ),
}
# Câu trả lời giả của model cho tin "fee": mọi trích dẫn có thật trong chữ, nên máy chủ giữ kênh, trích dẫn và phí.
FR22_MODEL_REPLY = {
    "kind": "posting", "role": "backend", "branch": "none", "level": "junior", "title_level": "junior",
    "skills": [{"code": "java", "mentions": 1}], "unrecognised": [], "years_min": -1, "salary_min": -1, "salary_max": -1,
    "salary_currency": "none", "salary_period": "none", "salary_non_numeric": False, "company_named": False,
    "duties_described": False, "contacts": ["zalo", "telegram"],
    "contact_quotes": [{"channel": "zalo", "quote": "Liên hệ Zalo hoặc Telegram"}], "fee_mentions": ["đặt cọc 500.000đ phí hồ sơ"],
}
FR22_CHECK_PARAMS = {
    "role": "backend", "level": "junior", "skills": "java,sql,spring_boot,git,docker,mysql,kafka,linux",
    "have": "java,sql,spring_boot,git,docker,mysql", "years_min": "1", "salary_min": "10000000", "salary_max": "18000000",
    "salary_currency": "vnd", "salary_period": "month", "company_named": "false", "contacts": "zalo,telegram", "fees": "1",
    "duties_described": "false", "title_level": "junior",
}
FR22_SIGNALS_PROBE = r"""
import dataclasses, json, random, sys
from collections.abc import Mapping
from fastapi.testclient import TestClient
import haido_api.fake_market as fake_market
from haido_api.main import app
from haido_api.market_overview import build_market_overview
from haido_api.posting_read import FakePostingReader, ModelPostingReader
from haido_core.config import load_rules
from haido_core.extract.gate import ExtractGateConfig

fx = json.load(sys.stdin)
cfg = ExtractGateConfig(model="gate-model", prompt_version="gate", config_version="gate", api_key="gate-not-a-key")
client = TestClient(app)

def read_fake(key):
    return FakePostingReader().read(fx["texts"][key]).data.model_dump(mode="json")

def read_model(reply):
    raw = json.dumps(reply, ensure_ascii=False)
    return ModelPostingReader(config=cfg, llm_caller=lambda s, u: raw).read(fx["texts"]["fee"]).data.model_dump(mode="json")

def check(params):
    resp = client.get("/api/v1/posting-check", params=params)
    if resp.status_code != 200:
        raise RuntimeError("posting-check returned %d" % resp.status_code)
    return resp.json()["data"]

seen = []
real_build = fake_market.build_market_overview
def spy(counts, rules):
    seen.append(counts)
    return real_build(counts, rules)
fake_market.build_market_overview = spy

def overview():
    return fake_market.FakeMarket().market_overview().data.model_dump(mode="json")

cases = {
    "posting_read_backend": lambda: read_fake("backend"),
    "posting_read_fee": lambda: read_fake("fee"),
    "posting_read_cloud": lambda: read_fake("cloud"),
    "posting_read_model": lambda: read_model(fx["reply"]),
    "posting_check": lambda: check(fx["params"]),
    "market_overview": overview,
}
out = {"base": {k: f() for k, f in cases.items()}, "again": {k: f() for k, f in cases.items()}, "reordered": {}}

def reorder(value, rng):
    if isinstance(value, Mapping):
        items = list(value.items())
        rng.shuffle(items)
        return {k: reorder(v, rng) for k, v in items}
    if isinstance(value, tuple):
        return tuple(reorder(v, rng) for v in value)
    return value

def csv_shuffled(value, rng):
    items = value.split(",")
    rng.shuffle(items)
    return ",".join(items)

checks, replies, overviews = [], [], []
counts = seen[0]
rules = load_rules()
for seed in range(fx["shuffles"]):
    rng = random.Random(seed)
    params = dict(fx["params"])
    params["skills"] = csv_shuffled(params["skills"], rng)
    params["have"] = csv_shuffled(params["have"], rng)
    checks.append(check(params))
    replies.append(read_model(reorder(fx["reply"], rng)))
    fields = {f.name: reorder(getattr(counts, f.name), rng) for f in dataclasses.fields(counts)}
    overviews.append(real_build(dataclasses.replace(counts, **fields), rules)[0].model_dump(mode="json"))
out["reordered"] = {"posting_check": checks, "posting_read_model": replies, "market_overview": overviews}
print(json.dumps(out, sort_keys=True, ensure_ascii=False))
"""


def _fr22_signals_probe(hash_seed: str) -> tuple[dict | None, str]:
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = hash_seed
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT)
    # Cổng luôn đo nguồn giả tất định: không để biến môi trường của máy chạy đổi nguồn đọc hay nguồn số liệu.
    for name in [k for k in env if k.startswith("HAIDO_MARKET_SOURCE") or k == "HAIDO_POSTING_READER"]:
        del env[name]
    payload = json.dumps({
        "texts": FR22_SIGNAL_TEXTS, "reply": FR22_MODEL_REPLY, "params": FR22_CHECK_PARAMS, "shuffles": FR22_SIGNAL_SHUFFLES,
    })
    try:
        done = subprocess.run(
            [sys.executable, "-c", FR22_SIGNALS_PROBE], input=payload, capture_output=True, text=True,
            encoding="utf-8", errors="replace", env=env, cwd=str(ROOT), timeout=120, check=False,
        )
    except subprocess.TimeoutExpired:
        return None, "PYTHONHASHSEED=%s: signals probe timed out" % hash_seed
    if done.returncode != 0:
        tail = ((done.stderr or "").strip().splitlines() or ["no stderr"])[-1]
        return None, "PYTHONHASHSEED=%s: signals probe crashed: %s" % (hash_seed, tail[:160])
    try:
        return json.loads(done.stdout or ""), ""
    except ValueError:
        return None, "PYTHONHASHSEED=%s: signals probe printed unreadable output" % hash_seed


FR22_SIGNAL_SHUFFLES = 5


def _fr22_signals_hits() -> list[str]:
    hits: list[str] = []
    if not (ROOT / FR22_WEB_TEST).is_file():
        hits.append("%s missing: web insight sentences are not checked" % FR22_WEB_TEST)
    runs: dict[str, dict] = {}
    for seed in ("0", "1"):
        result, problem = _fr22_signals_probe(seed)
        if result is None:
            hits.append(problem)
        else:
            runs[seed] = result
    for seed, result in runs.items():
        base, again = result.get("base") or {}, result.get("again") or {}
        for name in FR22_SIGNAL_CASES:
            if name not in base or base.get(name) in (None, {}, []):
                hits.append("PYTHONHASHSEED=%s: %s missing from the signals probe" % (seed, name))
            elif again.get(name) != base[name]:
                hits.append("PYTHONHASHSEED=%s: %s gave a different result on the same input" % (seed, name))
        for name, variants in sorted((result.get("reordered") or {}).items()):
            bad = sum(1 for other in variants if other != base.get(name))
            if bad or not variants:
                hits.append("PYTHONHASHSEED=%s: %s: %d of %d reordered inputs gave a different result" % (seed, name, bad, len(variants)))
    if len(runs) == 2:
        for name in FR22_SIGNAL_CASES:
            if runs["0"].get("base", {}).get(name) != runs["1"].get("base", {}).get(name):
                hits.append("%s differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1" % name)
    return hits


@gate("FR-22", "Determinism: order, match, signals, insights")
def gate_fr22_tat_dinh():
    path_order_file = ROOT / "haido_core" / "domain" / "path_order.py"
    if not path_order_file.is_file():
        return check_deferred("FR-22")

    hits: list[str] = []
    runs: dict[str, dict] = {}
    for seed in ("0", "1"):
        result, problem = _fr22_probe(seed)
        if result is None:
            hits.append(problem)
        else:
            runs[seed] = result
    for seed, result in runs.items():
        if result.get("base") != FR22_EXPECTED:
            hits.append("PYTHONHASHSEED=%s: order is %s, expected %s" % (seed, result.get("base"), FR22_EXPECTED))
        bad = sum(1 for other in result.get("shuffled", []) if other != result.get("base"))
        if bad or not result.get("shuffled"):
            hits.append("PYTHONHASHSEED=%s: %d of %d shuffled requests gave a different order"
                        % (seed, bad, len(result.get("shuffled", []))))
        if result.get("batch") != [FR22_EXPECTED, FR22_EXPECTED]:
            hits.append("PYTHONHASHSEED=%s: a batch of two requests did not give the same order twice" % seed)
    if len(runs) == 2 and runs["0"] != runs["1"]:
        hits.append("result differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1")
    match_checked = (ROOT / "haido_api" / "posting_match.py").is_file()
    if match_checked:
        hits.extend(_fr22_match_hits())
    # AC2 của #139 xong (2026-12-08): tín hiệu và câu nhận định nằm trong cổng, sổ hoãn không còn mục FR-22.
    signals_checked = all((ROOT / "haido_api" / name).is_file() for name in ("posting_read.py", "market_overview.py"))
    if signals_checked:
        hits.extend(_fr22_signals_hits())
    if hits:
        return FAIL, "order_path, build_match, signals or insight sentences are not deterministic or not in FR-22 order", hits

    checked = "expected order, %d shuffles, PYTHONHASHSEED 0/1, batch" % FR22_SHUFFLES
    if match_checked:
        checked += ", match level (build_match twice and reordered)"
    if signals_checked:
        checked += ", signals and insight sentences (%d cases twice, %d reorderings, web: %s)" % (
            len(FR22_SIGNAL_CASES), FR22_SIGNAL_SHUFFLES, FR22_WEB_TEST)
    return PASS, "order check passed (%s)" % checked, []


# ---------------------------------------------------------------- AD-11
@gate("AD-11", "Privacy: no CV text and no PII in committed data")
def gate_ad11_ad21_rieng_tu():
    schema_dirs = [d for d in ("haido_core/db", "haido_core", "haido_api", "migrations", "alembic") if (ROOT / d).is_dir()]
    bad_cols = re.compile(r"\b(cv_text|jd_text|resume_text|raw_jd|job_text|pasted_text|cv_content)\b", re.I)
    hits = []
    if schema_dirs:
        for f in py_files(*schema_dirs):
            for i, line in enumerate(read(f).splitlines(), 1):
                m = bad_cols.search(line)
                if m:
                    hits.append("%s:%d: forbidden column name '%s'" % (f.relative_to(ROOT).as_posix(), i, m.group(1)))

    # CV chỉ được xử lý trong bộ nhớ (#140): haido_api không dùng đường upload có thể ghi file tạm ra đĩa.
    upload_rx = {
        "UploadFile": re.compile(r"\bUploadFile\b"),
        "File(": re.compile(r"\bFile\s*\("),
        ".form(": re.compile(r"\.form\s*\("),
        "tempfile": re.compile(r"\btempfile\b"),
        "formparsers": re.compile(r"\bformparsers\b"),
        "MultiPartParser": re.compile(r"\bMultiPartParser\b"),
        "FormParser": re.compile(r"\bFormParser\b"),
        "parse_form": re.compile(r"\bparse_form\b"),
        "create_form_parser": re.compile(r"\bcreate_form_parser\b"),
        "_get_form": re.compile(r"\b_get_form\b"),
        "SpooledTemporaryFile": re.compile(r"\bSpooledTemporaryFile\b"),
        "NamedTemporaryFile": re.compile(r"\bNamedTemporaryFile\b"),
        "Form(": re.compile(r"\bForm\s*\("),
    }
    for f in py_files("haido_api"):
        if "tests" in f.relative_to(ROOT).parts:
            continue
        for i, line in enumerate(read(f).splitlines(), 1):
            for name, rx in upload_rx.items():
                if rx.search(line):
                    hits.append("%s:%d: forbidden upload API '%s' (AD-11: CV is handled in memory)" % (f.relative_to(ROOT).as_posix(), i, name))

    # Scan committed data files outside tests
    email_rx = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
    phone_rx = re.compile(r"(?:\+84|0)(?:3[2-9]|5[2689]|7[06-9]|8[1-9]|9[0-9])\d{7}\b")

    data_targets = [d for d in ("data", "haido_core/data") if (ROOT / d).is_dir()]
    data_files = []
    for d in data_targets:
        for f in (ROOT / d).rglob("*"):
            if not f.is_file():
                continue
            if any(p in f.parts for p in ("tests", "__pycache__", "node_modules", ".git", ".venv", "venv")):
                continue
            if f.suffix in {".json", ".jsonl", ".csv", ".tsv", ".txt"}:
                data_files.append(f)

    for f in data_files:
        for i, line in enumerate(read(f).splitlines(), 1):
            if email_rx.search(line):
                hits.append("%s:%d: detected email address in data file" % (f.relative_to(ROOT).as_posix(), i))
            if phone_rx.search(line):
                hits.append("%s:%d: detected Vietnamese phone number in data file" % (f.relative_to(ROOT).as_posix(), i))

    return (FAIL if hits else PASS), "scanned schema and data files", hits


# ---------------------------------------------------------------- AD-25
@gate("AD-25", "Alembic single head")
def gate_ad25_mot_head_alembic():
    vers = None
    for cand in ("migrations/versions", "alembic/versions", "haido_core/db/migrations/versions"):
        if (ROOT / cand).is_dir():
            vers = ROOT / cand
            break
    if vers is None:
        return SKIP, "migration directory not present yet", []
    revs, downs = set(), set()
    for f in vers.glob("*.py"):
        txt = read(f)
        try:
            tree = ast.parse(txt, filename=f.name)
            for node in tree.body:
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            if target.id == "revision" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                                revs.add(node.value.value)
                            elif target.id == "down_revision":
                                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                                    downs.add(node.value.value)
                                elif isinstance(node.value, (ast.Tuple, ast.List)):
                                    for elt in node.value.elts:
                                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                            downs.add(elt.value)
                elif isinstance(node, ast.AnnAssign):
                    if isinstance(node.target, ast.Name):
                        if node.target.id == "revision" and node.value and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                            revs.add(node.value.value)
                        elif node.target.id == "down_revision" and node.value:
                            if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                                downs.add(node.value.value)
                            elif isinstance(node.value, (ast.Tuple, ast.List)):
                                for elt in node.value.elts:
                                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                        downs.add(elt.value)
        except Exception:
            m = re.search(r"^revision(?::\s*str)?\s*=\s*['\"]([^'\"]+)", txt, re.M)
            d = re.search(r"^down_revision(?::\s*[^=]+)?\s*=\s*(?:['\"]([^'\"]+)|\(([^)]+)\))", txt, re.M)
            if m:
                revs.add(m.group(1))
            if d:
                if d.group(1):
                    downs.add(d.group(1))
                elif d.group(2):
                    for item in re.findall(r"['\"]([^'\"]+)['\"]", d.group(2)):
                        downs.add(item)
    heads = sorted(revs - downs)
    if len(revs) == 0:
        return FAIL, "no parsable revisions found", []
    if len(heads) != 1:
        return FAIL, "%d heads found" % len(heads), heads
    return PASS, "%d migrations, %d head" % (len(revs), len(heads)), []


GATES = [v for k, v in sorted(globals().items()) if k.startswith("gate_") and callable(v)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--require", nargs="*", default=[],
                    help="gate codes that must really run; SKIP counts as a failure")
    args = ap.parse_args()

    # Chi tiết của cổng FAIL có thể chứa tiếng Việt; ống cp1252 không mã hóa được thì thay ký tự, không ném lỗi.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    for g in GATES:
        g()

    width = max(len(n) for _, n, _, _ in RESULTS)
    broken = 0
    print("Architecture gates - AD-24\n")
    for code, name, status, detail in RESULTS:
        forced = status == SKIP and code in args.require
        mark = "x" if status == FAIL or forced else ("-" if status == SKIP else "v")
        print(" [%s] %-12s %-*s  %s" % (mark, code, width, name, status + (" (required)" if forced else "")))
        if status == FAIL or forced:
            broken += 1
            for d in detail[:10]:
                print("        %s" % d)
            if len(detail) > 10:
                print("        ... and %d more lines" % (len(detail) - 10))
        elif status == SKIP and detail:
            print("        %s" % detail[0])
        elif status == PASS and DEFERRED_NOTE in detail[0]:
            print("        %s" % detail[0])

    n_dat = sum(1 for _, _, s, _ in RESULTS if s == PASS)
    n_bo = sum(1 for _, _, s, _ in RESULTS if s == SKIP)
    print("\n%d gates: %d pass, %d skipped (code not present yet), %d failed" % (len(RESULTS), n_dat, n_bo, broken))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
