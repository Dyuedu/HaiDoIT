"""#139 AC2 (hạn 2026-12-13) — cùng đầu vào thì cùng mức khớp, cùng tín hiệu của tin dán và cùng câu nhận định.

Phần thứ tự lộ trình nằm ở `tests/domain/test_fr22_order_path.py`; phần mức khớp (`build_match`) ở cổng FR-22 và
`tests/tools/test_fr22_tat_dinh.py`. File này phủ ba thứ còn lại, mỗi thứ là một mục của bảng `CASES`:

- tín hiệu của tin dán: trường đọc của bước một (`fee_mentions`, `contacts`, `contact_quotes`, `company_named`,
  `title_level`...) qua nguồn giả và qua cổng model với câu trả lời giả cố định; mục `warnings` và `market` của bước hai;
- mức khớp trong response `GET /api/v1/posting-check`;
- câu nhận định của toàn cảnh thị trường: các trường máy chủ tính sẵn (`experience_open`, `city_lead`, các thứ hạng) mà web
  ghép thành câu. Câu của web có test riêng: `web/tests/gh139-tat-dinh-cau-nhan-dinh.test.ts`.

Muốn phủ thêm một tín hiệu (ví dụ bảng kiểm cảnh báo của #126): thêm một hàm không tham số trả giá trị JSON vào `CASES`.
Mọi test dưới đây tự chạy với mục mới: hai lần cùng đầu vào, và hai tiến trình `PYTHONHASHSEED` 0 và 1.
Cổng FR-22 (`tools/gates/check_gates.py`) chạy cùng loại phép kiểm trong probe riêng của nó.
"""

from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from posting_samples import (
    BACKEND_TEXT,
    CLOUD_TEXT,
    FEE_TEXT,
    HAVE_16_OF_18,
    POSTING_SKILLS,
    csv,
)

from haido_api import fake_market
from haido_api.main import app
from haido_api.market_overview import OverviewCounts, build_market_overview
from haido_api.posting_read import FakePostingReader, ModelPostingReader
from haido_core.config import load_rules
from haido_core.extract.gate import ExtractGateConfig
from tools.gates import check_gates

pytestmark = pytest.mark.determinism

ROOT = Path(__file__).resolve().parents[2]
CHECK_URL = "/api/v1/posting-check"
CFG = ExtractGateConfig(model="claude-test-model", prompt_version="posting-read-test", config_version="cfg-test", api_key="sk-test-khong-that")

MODEL_REPLY: dict[str, Any] = {
    "kind": "posting",
    "role": "backend",
    "branch": "none",
    "level": "junior",
    "title_level": "junior",
    "skills": [{"code": "java", "mentions": 1}],
    "unrecognised": [],
    "years_min": -1,
    "salary_min": -1,
    "salary_max": -1,
    "salary_currency": "none",
    "salary_period": "none",
    "salary_non_numeric": False,
    "company_named": False,
    "duties_described": False,
    "contacts": ["zalo", "telegram"],
    "contact_quotes": [{"channel": "zalo", "quote": "Liên hệ Zalo hoặc Telegram"}],
    "fee_mentions": ["đặt cọc 500.000đ phí hồ sơ"],
}
"""Câu trả lời giả của model cho `FEE_TEXT`: mọi trích dẫn có thật trong chữ, nên máy chủ giữ cả (kênh, trích dẫn, phí)."""

CHECK_PARAMS: dict[str, str] = {
    "role": "backend",
    "level": "junior",
    "skills": csv(POSTING_SKILLS),
    "have": csv(HAVE_16_OF_18),
    "years_min": "1",
    "salary_min": "10000000",
    "salary_max": "18000000",
    "salary_currency": "vnd",
    "salary_period": "month",
    "company_named": "false",
    "contacts": "zalo,telegram",
    "fees": "1",
    "duties_described": "false",
    "title_level": "junior",
}
"""Query của bước hai cho một tin có phí, không tên công ty, liên hệ qua Zalo và Telegram: đủ để mọi dấu hiệu có việc làm."""


def _read_fake(text: str) -> dict[str, Any]:
    return FakePostingReader().read(text).data.model_dump(mode="json")


def _read_model(text: str, reply: Mapping[str, Any] = MODEL_REPLY) -> dict[str, Any]:
    raw = json.dumps(reply, ensure_ascii=False)
    return ModelPostingReader(config=CFG, llm_caller=lambda _system, _user: raw).read(text).data.model_dump(mode="json")


def _check(params: Mapping[str, str] = CHECK_PARAMS) -> dict[str, Any]:
    resp = TestClient(app).get(CHECK_URL, params=dict(params))
    assert resp.status_code == 200, resp.text
    body: dict[str, Any] = resp.json()
    return body["data"]


def _overview() -> dict[str, Any]:
    return fake_market.FakeMarket().market_overview().data.model_dump(mode="json")


CASES: dict[str, Callable[[], Any]] = {
    "posting_read_fake_backend": lambda: _read_fake(BACKEND_TEXT),
    "posting_read_fake_fee": lambda: _read_fake(FEE_TEXT),
    "posting_read_fake_cloud": lambda: _read_fake(CLOUD_TEXT),
    "posting_read_model_fee": lambda: _read_model(FEE_TEXT),
    "posting_check": _check,
    "market_overview": _overview,
}
"""Tên mục -> hàm không tham số trả giá trị JSON. Thêm tín hiệu hay câu nhận định mới: thêm một mục ở đây."""

SIGNAL_FIELDS = ("fee_mentions", "contacts", "contact_quotes", "company_named", "title_level")
"""Trường đọc của bước một mà #126 dùng làm tín hiệu."""


@pytest.mark.parametrize("name", sorted(CASES))
def test_gh139_cung_dau_vao_hai_lan_cung_ket_qua(name: str) -> None:
    first = CASES[name]()
    assert first, f"{name} trả rỗng: phép kiểm không có gì để so"
    assert CASES[name]() == first


def test_gh139_cac_muc_phu_du_truong_tin_hieu() -> None:
    reads = [CASES[n]() for n in sorted(CASES) if n.startswith("posting_read_")]
    for field in SIGNAL_FIELDS:
        assert any(read[field] not in (None, [], False) for read in reads), f"không mục nào có {field} khác rỗng"
    assert any(read["company_named"] is True for read in reads) and any(read["company_named"] is False for read in reads)


def test_gh139_doc_bang_model_giu_kenh_trich_dan_va_phi() -> None:
    read = _read_model(FEE_TEXT)
    assert read["contacts"] == ["zalo", "telegram"]
    assert [q["channel"] for q in read["contact_quotes"]] == ["zalo"]
    assert read["fee_mentions"] and read["title_level"] == "junior" and read["company_named"] is False


def test_gh139_posting_check_co_du_ba_muc() -> None:
    data = _check()
    assert data["match"]["status"] == "ready"
    assert {"match", "market", "warnings"} <= set(data)


def _shuffled_csv(value: str, seed: int) -> str:
    items = value.split(",")
    random.Random(seed).shuffle(items)
    return ",".join(items)


@pytest.mark.parametrize("seed", range(10))
def test_gh139_posting_check_doi_thu_tu_ky_nang_va_ho_so_khong_doi_ket_qua(seed: int) -> None:
    base = _check()
    params = {**CHECK_PARAMS, "skills": _shuffled_csv(CHECK_PARAMS["skills"], seed), "have": _shuffled_csv(CHECK_PARAMS["have"], seed + 100)}
    assert _check(params) == base


def _reordered(mapping: Mapping[Any, Any], rng: random.Random) -> dict[Any, Any]:
    items = list(mapping.items())
    rng.shuffle(items)
    return {k: (_reordered(v, rng) if isinstance(v, Mapping) else v) for k, v in items}


def _captured_counts(monkeypatch: pytest.MonkeyPatch) -> OverviewCounts:
    seen: list[OverviewCounts] = []

    def spy(counts: OverviewCounts, rules: Any) -> Any:
        seen.append(counts)
        return build_market_overview(counts, rules)

    monkeypatch.setattr(fake_market, "build_market_overview", spy)
    fake_market.FakeMarket().market_overview()
    assert len(seen) == 1
    return seen[0]


@pytest.mark.parametrize("seed", range(10))
def test_gh139_toan_canh_doi_thu_tu_so_dem_khong_doi_cau_nhan_dinh(seed: int, monkeypatch: pytest.MonkeyPatch) -> None:
    counts = _captured_counts(monkeypatch)
    rules = load_rules()
    base, _ = build_market_overview(counts, rules)
    rng = random.Random(seed)
    shuffled = replace(
        counts,
        total_mix=_reordered(counts.total_mix, rng),
        roles={k: (n, _reordered(mix, rng)) for k, (n, mix) in _reordered(counts.roles, rng).items()},
        role_entry=_reordered(counts.role_entry, rng),
        places=_reordered(counts.places, rng),
        role_places=_reordered(counts.role_places, rng),
        years_upto=_reordered(counts.years_upto, rng),
    )
    other, _ = build_market_overview(shuffled, rules)
    assert other.model_dump(mode="json") == base.model_dump(mode="json")
    assert base.experience_open is not None and base.city_lead is not None


def _run_cases(seed: str) -> dict[str, Any]:
    code = (
        "import json, sys; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[1] + '/tests/api'); "
        "from tests.api.test_gh139_tat_dinh_tin_hieu_insights import CASES; "
        "print(json.dumps({k: CASES[k]() for k in sorted(CASES)}, sort_keys=True, ensure_ascii=False))"
    )
    env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(
        [sys.executable, "-c", code, str(ROOT)], capture_output=True, text=True, encoding="utf-8", env=env, cwd=ROOT, check=False
    )
    assert done.returncode == 0, done.stderr[-2000:]
    out: dict[str, Any] = json.loads(done.stdout)
    return out


def test_gh139_hai_hat_giong_bam_cung_ket_qua() -> None:
    runs = [_run_cases(seed) for seed in ("0", "1")]
    assert set(runs[0]) == set(CASES)
    assert runs[0] == runs[1]


def test_gh139_probe_cua_cong_on_dinh_qua_hai_hat_giong() -> None:
    results = []
    for seed in ("0", "1"):
        result, problem = check_gates._fr22_signals_probe(seed)
        assert result is not None, problem
        assert set(result["base"]) >= set(check_gates.FR22_SIGNAL_CASES)
        assert result["again"] == result["base"]
        for name, variants in result["reordered"].items():
            assert variants and all(v == result["base"][name] for v in variants), name
        results.append(result)
    assert results[0] == results[1]
