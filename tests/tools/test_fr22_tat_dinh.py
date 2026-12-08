"""Kiểm thử cổng FR-22: tính tất định của lộ trình học."""

import io
import json
import shutil
import sys
from pathlib import Path

import pytest

import tools.gates.check_gates as check_gates

# Mọi fixture "sổ hoãn còn hạn" dùng ngày rất xa, để test không đỏ theo lịch. Chỉ các test trên
# repo thật (`test_fr22_real_repo_*`) gắn với hạn 2026-12-13 và cố ý đỏ sau ngày đó (xem chú thích ở đó).
FUTURE = "2099-12-31"


def test_fr22_no_order_path_with_valid_ledger_skips(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)

    gates_dir = tmp_path / "tools" / "gates"
    gates_dir.mkdir(parents=True)
    ledger = {
        "FR-22": {
            "issue": "https://github.com/Dyuedu/HaiDoIT/issues/22",
            "due": FUTURE
        }
    }
    (gates_dir / "deferred.json").write_text(json.dumps(ledger), encoding="utf-8")

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.SKIP
    assert "deferred" in detail.lower() or FUTURE in detail


def test_fr22_no_order_path_with_expired_ledger_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)

    gates_dir = tmp_path / "tools" / "gates"
    gates_dir.mkdir(parents=True)
    ledger = {
        "FR-22": {
            "issue": "https://github.com/Dyuedu/HaiDoIT/issues/22",
            "due": "2020-01-01"
        }
    }
    (gates_dir / "deferred.json").write_text(json.dumps(ledger), encoding="utf-8")

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.FAIL
    assert any("quá hạn" in d.lower() or "expired" in d.lower() for d in [detail] + hits)


def test_fr22_no_order_path_with_invalid_issue_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)

    gates_dir = tmp_path / "tools" / "gates"
    gates_dir.mkdir(parents=True)
    ledger = {
        "FR-22": {
            "issue": "not-a-valid-url",
            "due": FUTURE
        }
    }
    (gates_dir / "deferred.json").write_text(json.dumps(ledger), encoding="utf-8")

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.FAIL


def test_fr22_no_order_path_missing_ledger_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.FAIL


REAL_DOMAIN = Path(check_gates.__file__).resolve().parents[2] / "haido_core" / "domain"
ISSUE_139 = "https://github.com/Dyuedu/HaiDoIT/issues/139"
DUMMY_ECHO = """\
def order_path(requests):
    return requests
"""
DUMMY_GAPS_AS_IS = """

class PathOrderer:
    def order_path(self, requests):
        return tuple(requests.gaps)
"""


def _copy_domain(tmp_path: Path, path_order_source: str) -> None:
    """Dựng `haido_core/domain` tối thiểu: registry thật, kèm `path_order.py` do test chọn."""
    pkg = tmp_path / "haido_core"
    dom = pkg / "domain"
    dom.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (dom / "__init__.py").write_text("", encoding="utf-8")
    shutil.copy(REAL_DOMAIN / "registry.py", dom / "registry.py")
    (dom / "path_order.py").write_text(path_order_source, encoding="utf-8")


def _ledger(tmp_path: Path, **entries: dict) -> None:
    gates_dir = tmp_path / "tools" / "gates"
    gates_dir.mkdir(parents=True, exist_ok=True)
    (gates_dir / "deferred.json").write_text(json.dumps(entries), encoding="utf-8")


def _signals(due: str = FUTURE) -> dict:
    return {"issue": ISSUE_139, "due": due}


def _real_source() -> str:
    return (REAL_DOMAIN / "path_order.py").read_text(encoding="utf-8")


def test_fr22_dummy_order_path_that_returns_its_input_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, DUMMY_ECHO)
    _ledger(tmp_path, **{"FR-22": _signals()})

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.FAIL
    assert hits


def test_fr22_order_path_that_follows_input_order_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    # Sửa bản thật để bỏ tầng khóa (chỉ giữ thứ tự gaps đầu vào): kết quả phụ thuộc thứ tự đầu vào.
    broken = _real_source() + DUMMY_GAPS_AS_IS
    _copy_domain(tmp_path, broken)
    _ledger(tmp_path, **{"FR-22": _signals()})

    status, _detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.FAIL
    assert hits


def test_fr22_real_implementation_copied_to_a_tmp_root_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    _ledger(tmp_path, **{"FR-22": _signals()})

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.PASS, hits
    assert hits == []
    assert check_gates.DEFERRED_NOTE not in detail


# AC2 của #139 xong (2026-12-08): khi có `path_order.py`, cổng không còn đọc sổ hoãn. Mục FR-22 quá hạn hay thiếu
# đều không đổi kết quả; sổ chỉ còn dùng khi `path_order.py` vắng (các test `test_fr22_no_order_path_*`).
def test_fr22_gate_with_order_path_ignores_an_expired_ledger_entry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    _ledger(tmp_path, **{"FR-22": _signals("2020-01-01")})

    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.PASS, hits
    assert "2020-01-01" not in detail


def test_fr22_gate_with_order_path_passes_without_a_ledger_entry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    _ledger(tmp_path)

    status, _detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.PASS, hits


def test_fr22_real_repo_passes_with_signals_and_insights_checked_and_nothing_deferred():
    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.PASS, hits
    assert "signals and insight sentences" in detail
    assert check_gates.DEFERRED_NOTE not in detail
    assert "2026-12-13" not in detail
    assert "code not present yet" not in detail


def test_fr22_real_repo_ledger_no_longer_defers_fr22():
    ledger = json.loads((Path(check_gates.__file__).parent / "deferred.json").read_text(encoding="utf-8"))
    assert "FR-22" not in ledger


def test_fr22_ci_requires_the_gate():
    ci = (Path(check_gates.__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    line = next(row for row in ci.splitlines() if "check_gates.py --require" in row)
    assert "FR-22" in line.split()


def test_gh234_ci_gates_job_runs_with_project_dependencies():
    """Phần mức khớp của FR-22 gọi `build_match` (cần pydantic): job cổng phải cài phụ thuộc của dự án rồi chạy cổng bằng chúng.

    Thiếu bước này, CI báo `build_match crashed: ModuleNotFoundError: No module named 'pydantic'` (PR #375).
    """
    ci = (Path(check_gates.__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = ci.split("name: Architecture gates (AD-24)", 1)[1].split("\n  scraper:", 1)[0]
    assert "astral-sh/setup-uv@" in job
    assert "uv sync --locked" in job
    gate_line = next(row for row in job.splitlines() if "check_gates.py --require" in row)
    assert "uv run python tools/gates/check_gates.py" in gate_line


# ---------------------------------------------------------------- AC2 phải hiện trong log CI


def _run_main(monkeypatch: pytest.MonkeyPatch, *argv: str) -> int:
    monkeypatch.setattr(check_gates, "RESULTS", [])
    monkeypatch.setattr(check_gates, "GATES", [check_gates.gate_fr22_tat_dinh])
    monkeypatch.setattr(sys, "argv", ["check_gates.py", *argv])
    return check_gates.main()


def test_fr22_main_prints_a_deferral_reminder_for_a_pass(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    # Cơ chế in lời nhắc khi PASS vẫn giữ cho cổng khác dùng; FR-22 không còn phần hoãn nào.
    note = "checked; %s: x until %s (%s)" % (check_gates.DEFERRED_NOTE, FUTURE, ISSUE_139)
    reminder = check_gates.gate("X-0", "reminder")(lambda: (check_gates.PASS, note, []))
    monkeypatch.setattr(check_gates, "RESULTS", [])
    monkeypatch.setattr(check_gates, "GATES", [reminder])
    monkeypatch.setattr(sys, "argv", ["check_gates.py"])
    assert check_gates.main() == 0
    out = capsys.readouterr().out
    assert note in out


def test_fr22_main_prints_no_deferral_for_the_real_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    _ledger(tmp_path, **{"FR-22": _signals()})

    assert _run_main(monkeypatch, "--require", "FR-22") == 0
    out = capsys.readouterr().out
    assert "FR-22" in out
    assert "PASS" in out
    assert check_gates.DEFERRED_NOTE not in out


def test_fr22_main_does_not_print_detail_for_a_pass_without_a_reminder(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    quiet = check_gates.gate("X-1", "quiet")(lambda: (check_gates.PASS, "12 files scanned", []))
    monkeypatch.setattr(check_gates, "RESULTS", [])
    monkeypatch.setattr(check_gates, "GATES", [quiet])
    monkeypatch.setattr(sys, "argv", ["check_gates.py"])
    assert check_gates.main() == 0
    assert "12 files scanned" not in capsys.readouterr().out


def test_fr22_main_survives_vietnamese_in_a_failing_detail_on_a_cp1252_pipe(monkeypatch: pytest.MonkeyPatch):
    raw = io.BytesIO()
    pipe = io.TextIOWrapper(raw, encoding="cp1252", write_through=True)
    failing = check_gates.gate("X-2", "viet")(lambda: (check_gates.FAIL, "d", ["Khoảng trống không hợp lệ"]))
    monkeypatch.setattr(check_gates, "RESULTS", [])
    monkeypatch.setattr(check_gates, "GATES", [failing])
    monkeypatch.setattr(sys, "argv", ["check_gates.py"])
    monkeypatch.setattr(sys, "stdout", pipe)
    assert check_gates.main() == 1
    assert b"Kho" in raw.getvalue()


# ---------------------------------------------------------------- chính các phép kiểm của cổng
# Mỗi bản giả đúng hình dạng (class PathOrderer, lô trả tuple) nên probe không crash: cổng phải FAIL
# vì chính phép kiểm tương ứng. Test khẳng định câu hit cụ thể để xóa một phép kiểm là test đỏ.

_CLOSURE = """
from haido_core.domain.registry import as_batch


def _ancestors(r):
    before = {}
    for e in r.edges:
        before.setdefault(e.after, set()).add(e.before)
    seen, stack = set(), list(r.gaps)
    while stack:
        n = stack.pop()
        if n not in seen:
            seen.add(n)
            stack.extend(before.get(n, ()))
    return before, seen


class PathOrderer:
    def order_path(self, requests):
        batch = as_batch(requests)
        if batch is None:
            return self._one(requests)
        return tuple(self._one(x) for x in batch)
"""

# (a) Tất định, đúng hình dạng, nhưng SAI thứ tự: gaps cộng tổ tiên xếp A-Z.
DUMMY_ALPHABETICAL = _CLOSURE + """
    def _one(self, r):
        return tuple(sorted(_ancestors(r)[1]))
"""

# (b) Đúng thứ tự trên đầu vào gốc (hòa nhau thì theo vị trí trong `skills`, vốn đã A-Z), nhưng
# phụ thuộc thứ tự đầu vào: xáo `skills` là ra thứ tự khác.
DUMMY_INPUT_ORDER = _CLOSURE + """
    def _one(self, r):
        before, seen = _ancestors(r)
        by_id = {s.skill_id: s for s in r.skills}
        rank = {"core": 0, "common": 1, "rare": 2}
        waiting = [s.skill_id for s in r.skills if s.skill_id in seen]
        done, out = set(), []
        while waiting:
            ready = [n for n in waiting if before.get(n, set()) <= done]
            best = min(ready, key=lambda n: (by_id[n].stage, rank[by_id[n].band.value], -by_id[n].rate))
            out.append(best)
            done.add(best)
            waiting.remove(best)
        return tuple(out)
"""

# (c) Bản thật cho một yêu cầu, nhưng với lô thì chỉ trả phần tử đầu.
DUMMY_BAD_BATCH_SUFFIX = """

_real_order_path = PathOrderer.order_path


def _order_path(self, requests):
    if isinstance(requests, list | tuple):
        return _real_order_path(self, requests)[:1]
    return _real_order_path(self, requests)


PathOrderer.order_path = _order_path
"""

# (d) Thứ tự theo `hash(str)`: không phụ thuộc thứ tự đầu vào, nhưng đổi theo PYTHONHASHSEED.
DUMMY_HASH_SEED = _CLOSURE + """
    def _one(self, r):
        return tuple(sorted(_ancestors(r)[1], key=hash))
"""

# (e) Ném ValueError có tiếng Việt: probe phải báo được, không crash lúc đọc stderr.
DUMMY_VIETNAMESE_CRASH = """
class PathOrderer:
    def order_path(self, requests):
        raise ValueError("Khoảng trống é à")
"""


def _gate_on(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, source)
    _ledger(tmp_path, **{"FR-22": _signals()})
    return check_gates.gate_fr22_tat_dinh()


def _wanted(hits: list[str], *fragments: str) -> bool:
    return any(all(f in hit for f in fragments) for hit in hits)


def test_fr22_gate_fails_on_a_well_formed_but_wrong_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_on(tmp_path, monkeypatch, DUMMY_ALPHABETICAL)
    assert status == check_gates.FAIL
    assert _wanted(hits, "expected"), hits
    assert not _wanted(hits, "crashed"), hits
    assert not _wanted(hits, "shuffled"), hits
    assert not _wanted(hits, "differs between"), hits


def test_fr22_gate_fails_when_the_result_depends_on_input_order(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_on(tmp_path, monkeypatch, DUMMY_INPUT_ORDER)
    assert status == check_gates.FAIL
    assert _wanted(hits, "shuffled requests gave a different order"), hits
    assert not _wanted(hits, "expected"), hits  # đúng trên đầu vào gốc: chỉ phép kiểm xáo bắt được
    assert not _wanted(hits, "crashed"), hits


def test_fr22_gate_fails_when_a_batch_gives_a_different_shape(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_on(tmp_path, monkeypatch, _real_source() + DUMMY_BAD_BATCH_SUFFIX)
    assert status == check_gates.FAIL
    assert _wanted(hits, "batch of two requests"), hits
    assert not _wanted(hits, "expected"), hits
    assert not _wanted(hits, "crashed"), hits


def test_fr22_gate_fails_when_the_result_depends_on_the_hash_seed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_on(tmp_path, monkeypatch, DUMMY_HASH_SEED)
    assert status == check_gates.FAIL
    assert _wanted(hits, "differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1"), hits
    assert not _wanted(hits, "crashed"), hits


def test_fr22_gate_reports_a_vietnamese_crash_message_without_crashing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Windows: tiến trình con không ở chế độ UTF-8, stderr là cp1252. Bỏ các biến này để tái hiện.
    monkeypatch.delenv("PYTHONUTF8", raising=False)
    monkeypatch.delenv("PYTHONIOENCODING", raising=False)
    status, detail, hits = _gate_on(tmp_path, monkeypatch, DUMMY_VIETNAMESE_CRASH)
    assert status == check_gates.FAIL
    assert "gate crashed" not in detail
    assert _wanted(hits, "crashed", "ValueError", "Khoảng trống"), hits


def test_fr22_probe_runs_the_configured_number_of_shuffles():
    assert check_gates.FR22_SHUFFLES >= 20
    result, problem = check_gates._fr22_probe("0")
    assert result is not None, problem
    # Một biến thể đảo ngược cộng FR22_SHUFFLES biến thể xáo.
    assert len(result["shuffled"]) == check_gates.FR22_SHUFFLES + 1


def test_fr22_gate_compares_two_different_hash_seeds(monkeypatch: pytest.MonkeyPatch):
    seeds: list[str] = []
    real = check_gates._fr22_probe

    def spy(seed: str):
        seeds.append(seed)
        return real(seed)

    monkeypatch.setattr(check_gates, "_fr22_probe", spy)
    check_gates.gate_fr22_tat_dinh()
    assert len(set(seeds)) == 2


# ---------------------------------------------------------------- mức khớp của tin dán (#139 AC2, #234)


def test_fr22_gate_runs_the_match_level_check_on_the_real_repo():
    status, detail, hits = check_gates.gate_fr22_tat_dinh()
    assert status == check_gates.PASS, hits
    assert "match level (build_match twice and reordered)" in detail
    assert "match level, signals" not in detail  # mức khớp không còn nằm trong phần hoãn


def test_fr22_match_probe_gives_the_same_match_for_reordered_input_and_hash_seeds():
    results = []
    for seed in ("0", "1"):
        result, problem = check_gates._fr22_match_probe(seed)
        assert result is not None, problem
        assert result["again"] == result["base"]
        assert len(result["shuffled"]) == check_gates.FR22_SHUFFLES + 2
        assert all(other == result["base"] for other in result["shuffled"])
        results.append(result)
    assert results[0] == results[1]
    assert results[0]["base"]["cv_first"] and results[0]["base"]["level"]


def _gate_with_fake_match_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    (tmp_path / "haido_api").mkdir()
    (tmp_path / "haido_api" / "posting_match.py").write_text("", encoding="utf-8")
    _ledger(tmp_path, **{"FR-22": _signals()})
    monkeypatch.setattr(check_gates, "_fr22_match_probe", fake)
    return check_gates.gate_fr22_tat_dinh()


def _good_match() -> dict:
    base = {"status": "ready", "cv_first": ["java"], "groups": [{"group": "core"}], "level": {"percent": 50}}
    return {"base": base, "again": base, "shuffled": [base, base]}


def test_fr22_gate_passes_when_the_match_probe_is_stable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_with_fake_match_probe(tmp_path, monkeypatch, lambda _seed: (_good_match(), ""))
    assert status == check_gates.PASS, hits


def test_fr22_gate_fails_when_a_reordered_posting_changes_the_match(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bad = _good_match()
    bad["shuffled"] = [bad["base"], {**bad["base"], "cv_first": ["git", "java"]}]
    status, _detail, hits = _gate_with_fake_match_probe(tmp_path, monkeypatch, lambda _seed: (bad, ""))
    assert status == check_gates.FAIL
    assert _wanted(hits, "reordered postings or profiles gave a different match"), hits


def test_fr22_gate_fails_when_build_match_differs_between_two_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bad = _good_match()
    bad["again"] = {**bad["base"], "level": {"percent": 51}}
    status, _detail, hits = _gate_with_fake_match_probe(tmp_path, monkeypatch, lambda _seed: (bad, ""))
    assert status == check_gates.FAIL
    assert _wanted(hits, "different match on the same input"), hits


def test_fr22_gate_fails_when_the_match_differs_between_hash_seeds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def probe(seed: str):
        good = _good_match()
        if seed == "1":
            good["base"] = good["again"] = {**good["base"], "cv_first": ["java", "git"]}
            good["shuffled"] = [good["base"]]
        return good, ""

    status, _detail, hits = _gate_with_fake_match_probe(tmp_path, monkeypatch, probe)
    assert status == check_gates.FAIL
    assert _wanted(hits, "match differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1"), hits


def test_fr22_gate_reports_a_crashing_match_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_with_fake_match_probe(tmp_path, monkeypatch, lambda seed: (None, "PYTHONHASHSEED=%s: build_match crashed: x" % seed))
    assert status == check_gates.FAIL
    assert _wanted(hits, "build_match crashed"), hits


# ---------------------------------------------------------------- tín hiệu và câu nhận định (#139 AC2, 2026-12-08)


def test_fr22_signals_probe_covers_every_case_twice_and_reordered():
    result, problem = check_gates._fr22_signals_probe("0")
    assert result is not None, problem
    assert set(check_gates.FR22_SIGNAL_CASES) <= set(result["base"])
    assert {"posting_read_model", "posting_check", "market_overview"} <= set(result["reordered"])
    assert all(len(v) >= 2 for v in result["reordered"].values())


def _gate_with_fake_signals_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake, *, web_test: bool = True):
    monkeypatch.setattr(check_gates, "ROOT", tmp_path)
    _copy_domain(tmp_path, _real_source())
    (tmp_path / "haido_api").mkdir()
    for name in ("posting_read.py", "market_overview.py"):
        (tmp_path / "haido_api" / name).write_text("", encoding="utf-8")
    if web_test:
        path = tmp_path / check_gates.FR22_WEB_TEST
        path.parent.mkdir(parents=True)
        path.write_text("", encoding="utf-8")
    monkeypatch.setattr(check_gates, "_fr22_signals_probe", fake)
    return check_gates.gate_fr22_tat_dinh()


def _good_signals() -> dict:
    base = {name: {"value": name} for name in check_gates.FR22_SIGNAL_CASES}
    return {"base": base, "again": dict(base), "reordered": {"posting_check": [base["posting_check"]] * 2}}


def test_fr22_gate_passes_when_the_signals_probe_is_stable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, detail, hits = _gate_with_fake_signals_probe(tmp_path, monkeypatch, lambda _seed: (_good_signals(), ""))
    assert status == check_gates.PASS, hits
    assert "signals and insight sentences" in detail


def test_fr22_gate_fails_when_a_signal_differs_on_the_same_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bad = _good_signals()
    bad["again"] = {**bad["base"], "posting_read_fee": {"value": "other"}}
    status, _detail, hits = _gate_with_fake_signals_probe(tmp_path, monkeypatch, lambda _seed: (bad, ""))
    assert status == check_gates.FAIL
    assert _wanted(hits, "posting_read_fee", "different result on the same input"), hits


def test_fr22_gate_fails_when_reordered_input_changes_a_signal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bad = _good_signals()
    bad["reordered"] = {"posting_check": [bad["base"]["posting_check"], {"value": "moved"}]}
    status, _detail, hits = _gate_with_fake_signals_probe(tmp_path, monkeypatch, lambda _seed: (bad, ""))
    assert status == check_gates.FAIL
    assert _wanted(hits, "posting_check", "1 of 2 reordered inputs gave a different result"), hits


def test_fr22_gate_fails_when_a_signal_differs_between_hash_seeds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    def probe(seed: str):
        good = _good_signals()
        if seed == "1":
            good["base"] = {**good["base"], "market_overview": {"value": "seed"}}
            good["again"] = dict(good["base"])
        return good, ""

    status, _detail, hits = _gate_with_fake_signals_probe(tmp_path, monkeypatch, probe)
    assert status == check_gates.FAIL
    assert _wanted(hits, "market_overview", "differs between PYTHONHASHSEED=0 and PYTHONHASHSEED=1"), hits


def test_fr22_gate_fails_when_a_signal_case_is_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    bad = _good_signals()
    del bad["base"]["posting_read_model"]
    bad["again"] = dict(bad["base"])
    status, _detail, hits = _gate_with_fake_signals_probe(tmp_path, monkeypatch, lambda _seed: (bad, ""))
    assert status == check_gates.FAIL
    assert _wanted(hits, "posting_read_model", "missing"), hits


def test_fr22_gate_reports_a_crashing_signals_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_with_fake_signals_probe(
        tmp_path, monkeypatch, lambda seed: (None, "PYTHONHASHSEED=%s: signals probe crashed: x" % seed)
    )
    assert status == check_gates.FAIL
    assert _wanted(hits, "signals probe crashed"), hits


def test_fr22_gate_fails_without_the_web_insight_sentence_test(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    status, _detail, hits = _gate_with_fake_signals_probe(
        tmp_path, monkeypatch, lambda _seed: (_good_signals(), ""), web_test=False
    )
    assert status == check_gates.FAIL
    assert _wanted(hits, check_gates.FR22_WEB_TEST, "missing"), hits
