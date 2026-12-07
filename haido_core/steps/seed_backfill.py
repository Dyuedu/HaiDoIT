"""Nạp corpus lịch sử một lần, tách khỏi quan sát và tổng hợp hằng ngày."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import sqlalchemy as sa

from haido_core.domain.mapping import VocabularyMapper
from haido_core.domain.registry import Mention
from haido_core.vocab.skills import load_vocabulary, seed_version

_ALLOWED = {"raw", "rewritten_en"}
_BATCH = "initial-corpus-v1"


@dataclass(frozen=True, slots=True)
class BackfillImport:
    created: bool
    rows: int
    sha256: str


def _parse(raw: bytes, provenance_default: str) -> list[dict]:
    postings: dict[tuple[str, str], dict] = {}
    mapper = VocabularyMapper(load_vocabulary())
    for number, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            source = str(row.get("site") or row.get("source") or "").strip().lower()
            url = str(row.get("job_url") or "").strip()
            provenance = row.get("text_provenance") or provenance_default
            parts = urlsplit(url)
            if not source or parts.scheme not in {"http", "https"} or not parts.hostname or provenance not in _ALLOWED:
                raise ValueError
            extracted = row.get("extracted_info") or {}
            terms = [
                term
                for values in (row.get("skills"), extracted.get("skills_raw"), extracted.get("tech_stack"))
                if isinstance(values, list)
                for term in values
                if isinstance(term, str)
            ]
            mapped = mapper.map_mentions(tuple(Mention(term, 0, len(term)) for term in terms))
            codes = sorted({item.skill_id for item in mapped if item.skill_id is not None})
        except (ValueError, AttributeError, TypeError):
            raise ValueError(f"Dòng corpus {number} thiếu nguồn, URL hoặc provenance hợp lệ.") from None
        postings.setdefault((source, url), {
            "batch": _BATCH, "source": source, "source_url": url, "text_provenance": provenance, "skill_codes": codes,
        })
    if not postings:
        raise ValueError("Corpus seed rỗng.")
    return list(postings.values())


def import_seed_backfill(engine: sa.Engine, path: Path, day: date, provenance_default: str) -> BackfillImport:
    if provenance_default not in _ALLOWED:
        raise ValueError("Cần khai provenance mặc định của corpus.")
    raw = path.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    with engine.begin() as conn:
        conn.execute(sa.select(sa.func.pg_advisory_xact_lock(12_260_092)))
        current = conn.execute(
            sa.text("SELECT * FROM haido.seed_backfill WHERE name = :name"), {"name": _BATCH}
        ).one_or_none()
        if current is not None:
            if (current.sha256, current.snapshot_id, current.provenance_default) != (sha256, day, provenance_default):
                raise ValueError("Corpus ban đầu đã nạp với tệp, ngày hoặc provenance khác.")
            return BackfillImport(False, current.parsed_rows, sha256)
        rows = _parse(raw, provenance_default)
        conn.execute(sa.text("""
            INSERT INTO haido.seed_backfill (name, snapshot_id, sha256, provenance_default, parsed_rows, vocab_version)
            VALUES (:name, :day, :sha256, :provenance, :rows, :vocab)
        """), {
            "name": _BATCH, "day": day, "sha256": sha256, "provenance": provenance_default,
            "rows": len(rows), "vocab": seed_version(),
        })
        sql = sa.text("""
            INSERT INTO haido.seed_backfill_postings (batch, source, source_url, text_provenance, skill_codes)
            VALUES (:batch, :source, :source_url, :text_provenance, :skill_codes)
        """)
        conn.execute(sql, rows)
    return BackfillImport(True, len(rows), sha256)
