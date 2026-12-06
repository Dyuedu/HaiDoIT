"""Metadata công khai từ cùng tệp cấu hình với crawler và danh sách nguồn của kho."""

import json
from datetime import date
from pathlib import Path

from fastapi import APIRouter
from pydantic import BaseModel

from haido_core.config import load_rules

router = APIRouter()
_POLICY_FILE = Path(__file__).resolve().parents[2] / "scraper" / "data_policy.json"


class PublicDataPolicy(BaseModel):
    team: str
    contact_email: str
    updated_on: date
    sources: tuple[str, ...]


@router.get("/api/v1/data-policy", response_model=PublicDataPolicy)
def read_data_policy() -> PublicDataPolicy:
    config = json.loads(_POLICY_FILE.read_text(encoding="utf-8"))
    rules = load_rules()
    return PublicDataPolicy(**config, sources=rules.auto_sources)
