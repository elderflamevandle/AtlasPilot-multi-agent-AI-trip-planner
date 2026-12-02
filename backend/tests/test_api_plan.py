"""Tests for the /api/plan SSE endpoint using a mocked graph."""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.agent.schemas import TravelState
from app.main import create_app


class _FakeGraph:
    """A stand-in for the compiled graph with a scripted astream."""

    async def astream(self, inputs, config, stream_mode="updates"):
        yield {"startup": {"perception": TravelState(destination="Paris")}}
        yield {"planner": {"plan": None}}
        yield {"research_agent": {"completed_tasks": []}}
        yield {"draft": {"draft": "Day 1: Louvre"}}
        yield {"finalize": {"final_output": "Day 1: Louvre", "user_notes": []}}


def _parse_sse(body: str) -> list[dict]:
    events = []
    for line in body.splitlines():
        if line.startswith("data: "):
            events.append(json.loads(line[len("data: "):]))
    return events


def test_plan_streams_progress_then_result() -> None:
    with patch("app.api.plan.get_default_app", return_value=_FakeGraph()):
        client = TestClient(create_app())
        resp = client.post("/api/plan", json={"goal": "trip to Paris"})
        assert resp.status_code == 200
        events = _parse_sse(resp.text)

    types = [e["type"] for e in events]
    # five progress events then one result
    assert types.count("progress") == 5
    assert types[-1] == "result"

    labels = [e["label"] for e in events if e["type"] == "progress"]
    assert "Understanding your request…" in labels
    assert "Drafting your itinerary…" in labels

    result = events[-1]
    assert result["text"].startswith("Day 1: Louvre")
    assert result["perception"]["destination"] == "Paris"
    assert result["thread_id"]


def test_plan_generates_thread_id_when_absent() -> None:
    with patch("app.api.plan.get_default_app", return_value=_FakeGraph()):
        client = TestClient(create_app())
        resp = client.post("/api/plan", json={"goal": "trip"})
        events = _parse_sse(resp.text)
    assert events[-1]["thread_id"].startswith("web-")


def test_plan_rejects_empty_goal() -> None:
    client = TestClient(create_app())
    resp = client.post("/api/plan", json={"goal": ""})
    assert resp.status_code == 422
