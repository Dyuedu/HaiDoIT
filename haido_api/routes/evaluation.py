"""Khảo sát thử nghiệm riêng, chỉ nhận mã kỹ năng và câu trả lời đóng."""

import json
import os
from functools import lru_cache
from pathlib import Path
from secrets import randbelow
from typing import Annotated, Literal
from uuid import UUID, uuid4

import sqlalchemy as sa
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool

from haido_core.config import load_rules
from haido_core.db.engine import make_write_engine
from haido_core.vocab.skills import find_seed_skill

router = APIRouter(prefix="/api/v1/eval")
_FIXTURES = Path(__file__).resolve().parents[2] / "config" / "eval_fixtures" / "role-advice-v1.json"
_SCORE = Annotated[int, Field(ge=1, le=5)]
_MAX_REQUEST_BYTES = 2048


class Opening(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    group: Literal["in_school", "outside_school"]
    role: str
    skills: Annotated[list[str], Field(min_length=3, max_length=3)]
    clarity: _SCORE
    device: Literal["mobile", "desktop"]


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    skill: str
    decision: Literal["know", "learn", "skip"]


class Closing(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    clarity: _SCORE
    will_act: bool
    ratings: Annotated[list[_SCORE], Field(min_length=2, max_length=2)]
    preferred: Literal[0, 1]


class Trial(BaseModel):
    session_id: UUID
    scenario: str
    options: list[list[str]]


@lru_cache(maxsize=1)
def _engine(url: str) -> sa.Engine:
    return make_write_engine(url)


@lru_cache(maxsize=1)
def _fixtures() -> dict:
    return json.loads(_FIXTURES.read_text(encoding="utf-8"))


def _db() -> sa.Engine:
    url = os.environ.get("HAIDO_EVAL_DATABASE_URL", "")
    if not url:
        raise HTTPException(503)
    return _engine(url)


async def _payload[Payload: BaseModel](request: Request, schema: type[Payload]) -> Payload:
    raw = bytearray()
    async for piece in request.stream():
        if len(raw) + len(piece) > _MAX_REQUEST_BYTES:
            raise HTTPException(413)
        raw.extend(piece)
    try:
        return schema.model_validate_json(raw)
    except ValidationError as exc:
        safe_errors = [dict(problem, loc=("body",)) for problem in exc.errors(include_input=False)]
        raise RequestValidationError(safe_errors) from None


def _require_skill(code: str) -> None:
    if len(code) > 40 or find_seed_skill(code) is None:
        raise HTTPException(422)


def _start(payload: Opening) -> Trial:
    fixtures = _fixtures()
    scenario = fixtures["roles"].get(payload.role)
    if payload.role not in load_rules().roles or not scenario or len(set(payload.skills)) != 3:
        raise HTTPException(422)
    for code in payload.skills:
        _require_skill(code)
    trial_id = uuid4()
    flipped = randbelow(2) == 1
    with _db().begin() as conn:
        conn.execute(sa.text("""
            INSERT INTO haido.eval_sessions (id, group_code, role, guessed_skills, clarity_before, device, fixture, flipped)
            VALUES (:id, :group, :role, :skills, :clarity, :device, :fixture, :flipped)
        """), {**payload.model_dump(), "id": trial_id, "fixture": fixtures["version"], "flipped": flipped})
    choices = scenario["options"]
    return Trial(session_id=trial_id, scenario=scenario["scenario"], options=choices[::-1] if flipped else choices)


def _decision(session_id: UUID, payload: Decision) -> None:
    _require_skill(payload.skill)
    with _db().begin() as conn:
        active = conn.execute(
            sa.text("SELECT completed_at FROM haido.eval_sessions WHERE id = :id FOR UPDATE"), {"id": session_id}
        ).one_or_none()
        if active is None:
            raise HTTPException(404)
        if active.completed_at is not None:
            raise HTTPException(409)
        conn.execute(sa.text("""
            INSERT INTO haido.eval_events (session_id, skill, decision) VALUES (:id, :skill, :decision)
        """), {**payload.model_dump(), "id": session_id})


def _complete(session_id: UUID, payload: Closing) -> None:
    with _db().begin() as conn:
        row = conn.execute(
            sa.text("SELECT flipped, completed_at FROM haido.eval_sessions WHERE id = :id FOR UPDATE"), {"id": session_id}
        ).one_or_none()
        if row is None:
            raise HTTPException(404)
        if row.completed_at is not None:
            raise HTTPException(409)
        haido = int(row.flipped)
        conn.execute(sa.text("""
            UPDATE haido.eval_sessions
            SET completed_at = now(), clarity_after = :clarity, will_act = :will_act,
                rating_haido = :haido, rating_baseline = :baseline, preferred = :preferred
            WHERE id = :id
        """), {
            "id": session_id, "clarity": payload.clarity, "will_act": payload.will_act,
            "haido": payload.ratings[haido], "baseline": payload.ratings[1 - haido],
            "preferred": "haido" if payload.preferred == haido else "baseline",
        })


@router.post("/sessions", status_code=201)
async def start_session(request: Request) -> Trial:
    return await run_in_threadpool(_start, await _payload(request, Opening))


@router.post("/sessions/{session_id}/events", status_code=204)
async def record_event(request: Request, session_id: UUID) -> Response:
    await run_in_threadpool(_decision, session_id, await _payload(request, Decision))
    return Response(status_code=204)


@router.post("/sessions/{session_id}/complete", status_code=204)
async def complete_session(request: Request, session_id: UUID) -> Response:
    await run_in_threadpool(_complete, session_id, await _payload(request, Closing))
    return Response(status_code=204)
