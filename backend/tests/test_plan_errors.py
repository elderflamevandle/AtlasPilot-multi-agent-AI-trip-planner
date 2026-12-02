"""Tests for the plan endpoint error handling / hardening."""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api import plan as plan_mod
from app.main import create_app


def test_friendly_error_mapping() -> None:
    assert "rate-limited" in plan_mod._friendly_error("HTTP 429 rate limit exceeded")
    assert "credentials" in plan_mod._friendly_error("Invalid API key (401)")
    assert "timed out" in plan_mod._friendly_error("request timeout")
    assert "went wrong" in plan_mod._friendly_error("some weird error")


class _ExplodingGraph:
    async def astream(self, inputs, config, stream_mode="updates"):
        raise RuntimeError("HTTP 429 rate limit")
        yield  # pragma: no cover - make this an async generator


def test_plan_emits_friendly_error_event() -> None:
    with patch("app.api.plan.get_default_app", return_value=_ExplodingGraph()):
        client = TestClient(create_app())
        resp = client.post("/api/plan", json={"goal": "trip"})
    events = [
        json.loads(l[len("data: "):])
        for l in resp.text.splitlines()
        if l.startswith("data: ")
    ]
    assert events[-1]["type"] == "error"
    assert "rate-limited" in events[-1]["message"]
