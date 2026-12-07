"""Public data policy shared by the API and crawler images."""

import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
_SOURCE_POLICY = _ROOT / "scraper" / "data_policy.json"
_IMAGE_POLICY = _ROOT / "data_policy.json"


def load_data_policy() -> dict[str, str]:
    path = _SOURCE_POLICY if _SOURCE_POLICY.exists() else _IMAGE_POLICY
    return json.loads(path.read_text(encoding="utf-8"))


def crawler_user_agent() -> str:
    email = load_data_policy()["contact_email"]
    return f"HaiDoIT-research-bot/0.1 (non-commercial student research; contact: {email})"
