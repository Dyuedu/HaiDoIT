"""Metadata công khai từ cùng tệp cấu hình với crawler và danh sách nguồn của kho."""

from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel

from haido_core.config import load_rules
from haido_core.data_policy import load_data_policy

router = APIRouter()


class PublicDataPolicy(BaseModel):
    team: str
    contact_email: str
    updated_on: date
    sources: tuple[str, ...]


@router.get("/api/v1/data-policy", response_model=PublicDataPolicy)
def read_data_policy() -> PublicDataPolicy:
    config = load_data_policy()
    rules = load_rules()
    return PublicDataPolicy(**config, sources=rules.auto_sources)
