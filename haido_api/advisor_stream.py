"""Phát trạng thái Cố vấn dưới dạng SSE sau khi đã kiểm tra upload và đồng ý."""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import Request
from fastapi.responses import StreamingResponse

from haido_api.advisor_service import AdvisorStage, AdvisorUpload, build_advisor_roadmap
from haido_api.market_source import MarketReadModel

ADVISOR_STREAM = "text/event-stream"


async def _events(request: Request, upload: AdvisorUpload, source: MarketReadModel) -> AsyncIterator[str]:
    queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    def stage(value: AdvisorStage) -> None:
        queue.put_nowait({"type": "stage", "stage": value})

    async def run() -> None:
        try:
            result = await build_advisor_roadmap(upload, skill_rates_source=source, on_stage=stage)
        except Exception as exc:  # noqa: BLE001 - Reuse the JSON route error handlers after streaming starts.
            handlers = request.app.exception_handlers
            handler = next(handlers[cls] for cls in type(exc).__mro__ if cls in handlers)
            response = await handler(request, exc)
            queue.put_nowait({"type": "error", "status": response.status_code, **json.loads(response.body)})
        else:
            queue.put_nowait({"type": "result", "body": result.model_dump(mode="json")})

    task = asyncio.create_task(run())
    try:
        while True:
            event = await queue.get()
            yield "data: " + json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n\n"
            if event["type"] != "stage":
                return
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


def stream_advisor(request: Request, upload: AdvisorUpload, source: MarketReadModel) -> StreamingResponse:
    return StreamingResponse(
        _events(request, upload, source),
        media_type=ADVISOR_STREAM,
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
