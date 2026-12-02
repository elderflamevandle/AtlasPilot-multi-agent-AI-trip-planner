"""Tests for the trips repo and /api/trips endpoints.

The live CRUD test runs only when TEST_DATABASE_URL is set (a disposable
Postgres / Supabase test schema). Without it, we still test the row-mapping
helper and the graceful 503 when no database is configured.
"""

from __future__ import annotations

import datetime as dt
import os

import pytest
from fastapi.testclient import TestClient

from app.db.database import Database, TripsRepo, _row_to_trip
from app.main import create_app


def test_row_to_trip_parses_json_string() -> None:
    row = (
        "11111111-1111-1111-1111-111111111111",
        "sess-1",
        "thread-1",
        "Paris",
        '{"budget": "$2000"}',
        dt.datetime(2026, 1, 1, 12, 0, 0),
    )
    trip = _row_to_trip(row)
    assert trip["id"] == "11111111-1111-1111-1111-111111111111"
    assert trip["destination"] == "Paris"
    assert trip["form_payload"] == {"budget": "$2000"}
    assert trip["created_at"].startswith("2026-01-01")


def test_trips_endpoint_503_without_db(monkeypatch) -> None:
    # Force "no database configured" regardless of any developer .env, so the
    # lifespan leaves app.state.db as None and /api/trips returns 503.
    import app.config as config_mod
    import app.main as main_mod

    config_mod.get_settings.cache_clear()
    no_db = config_mod.Settings(_env_file=None, GROQ_API_KEY="x", SUPABASE_DB_URL="")
    monkeypatch.setattr(main_mod, "get_settings", lambda: no_db)

    with TestClient(create_app()) as client:
        resp = client.get("/api/trips", params={"session_id": "x"})
        assert resp.status_code == 503


@pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="needs TEST_DATABASE_URL"
)
@pytest.mark.asyncio
async def test_trips_crud_live() -> None:
    db = Database(os.environ["TEST_DATABASE_URL"])
    await db.connect()
    try:
        repo = TripsRepo(db.pool)
        created = await repo.create(
            session_id="sess-test",
            thread_id="thread-test",
            destination="Lisbon",
            form_payload={"budget": "$1500"},
        )
        assert created["destination"] == "Lisbon"

        trips = await repo.list_by_session("sess-test")
        assert any(t["id"] == created["id"] for t in trips)
    finally:
        await db.disconnect()
