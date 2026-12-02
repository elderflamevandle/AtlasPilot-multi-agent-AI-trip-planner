"""The /api/plan endpoint: run the agent and stream progress over SSE.

Event protocol (each line is ``data: <json>\\n\\n``):

* ``{"type": "progress", "node": "...", "label": "Researching options…"}``
  emitted as each graph node completes;
* ``{"type": "result", "text": "...", "perception": {...},
    "reflexion_score": n, "thread_id": "..."}`` once, at the end;
* ``{"type": "error", "message": "..."}`` if the run fails.
"""

from __future__ import annotations

import json
import uuid
from typing import Any, AsyncIterator, Optional

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent.graph import (
    NODE_PROGRESS_LABELS,
    TravelState,
    extract_output,
    get_default_app,
)

router = APIRouter(prefix="/api", tags=["plan"])


class PlanRequest(BaseModel):
    goal: str = Field(..., min_length=1, max_length=4000)
    thread_id: Optional[str] = None
    session_id: Optional[str] = None
    form_payload: dict[str, Any] = Field(default_factory=dict)


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload)}\n\n"


async def _plan_events(
    goal: str,
    thread_id: str,
    request: Request,
    session_id: Optional[str] = None,
    form_payload: Optional[dict[str, Any]] = None,
) -> AsyncIterator[str]:
    form_payload = form_payload or {}
    """Drive the graph and yield SSE lines."""
    graph = get_default_app()
    config = {"configurable": {"thread_id": thread_id}}

    final_state: dict[str, Any] = {}
    try:
        stream = graph.astream({"goal": goal}, config, stream_mode="updates")
        async for chunk in stream:
            if await request.is_disconnected():
                return
            # ``updates`` mode yields {node_name: state_delta} per step.
            for node_name, delta in chunk.items():
                label = NODE_PROGRESS_LABELS.get(node_name, node_name)
                yield _sse({"type": "progress", "node": node_name, "label": label})
                if isinstance(delta, dict):
                    final_state.update(delta)

        perception = final_state.get("perception")
        if isinstance(perception, TravelState):
            perception = perception.model_dump()

        destination = (perception or {}).get("destination") if perception else None

        # Persist the trip if a DB is configured and we have a session.
        await _maybe_save_trip(request, session_id, thread_id, destination, form_payload)

        yield _sse(
            {
                "type": "result",
                "text": extract_output(final_state),
                "perception": perception,
                "reflexion_score": final_state.get("reflexion_score", 0),
                "thread_id": thread_id,
            }
        )
    except Exception as exc:  # pragma: no cover - exercised via mocked tests
        yield _sse({"type": "error", "message": _friendly_error(str(exc))})


def _friendly_error(raw: str) -> str:
    """Map noisy upstream errors to a message safe to show a user."""
    low = raw.lower()
    if "rate limit" in low or "429" in low or "tokens per" in low:
        return (
            "The planner is briefly rate-limited. Please wait a moment and try "
            "again."
        )
    if "api key" in low or "401" in low or "authentication" in low:
        return "The server's AI credentials are misconfigured. Please try later."
    if "timeout" in low or "timed out" in low:
        return "Planning took too long and timed out. Please try a simpler request."
    return "Something went wrong while planning your trip. Please try again."


async def _maybe_save_trip(
    request: Request,
    session_id: Optional[str],
    thread_id: str,
    destination: Optional[str],
    form_payload: dict[str, Any],
) -> None:
    db = getattr(request.app.state, "db", None)
    if db is None or db.pool is None or not session_id:
        return
    from app.db.database import TripsRepo

    try:
        await TripsRepo(db.pool).create(
            session_id=session_id,
            thread_id=thread_id,
            destination=destination,
            form_payload=form_payload,
        )
    except Exception:
        pass  # saving a trip is best-effort; never fail the plan response


@router.post("/plan")
async def plan(req: PlanRequest, request: Request) -> StreamingResponse:
    thread_id = req.thread_id or f"web-{uuid.uuid4().hex[:12]}"
    return StreamingResponse(
        _plan_events(req.goal, thread_id, request, req.session_id, req.form_payload),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # disable proxy buffering for SSE
            "Connection": "keep-alive",
        },
    )
