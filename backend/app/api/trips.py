"""The /api/trips endpoints: save and list anonymous, session-scoped trips."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from app.db.database import TripsRepo

router = APIRouter(prefix="/api", tags=["trips"])


class TripCreate(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=200)
    thread_id: str = Field(..., min_length=1, max_length=200)
    destination: Optional[str] = Field(default=None, max_length=200)
    form_payload: dict[str, Any] = Field(default_factory=dict)


def _repo(request: Request) -> TripsRepo:
    db = getattr(request.app.state, "db", None)
    if db is None or db.pool is None:
        raise HTTPException(
            status_code=503,
            detail="Database is not configured. Set SUPABASE_DB_URL.",
        )
    return TripsRepo(db.pool)


@router.post("/trips", status_code=201)
async def create_trip(req: TripCreate, request: Request) -> dict[str, Any]:
    repo = _repo(request)
    return await repo.create(
        session_id=req.session_id,
        thread_id=req.thread_id,
        destination=req.destination,
        form_payload=req.form_payload,
    )


@router.get("/trips")
async def list_trips(
    request: Request,
    session_id: str = Query(..., min_length=1, max_length=200),
) -> dict[str, Any]:
    repo = _repo(request)
    trips = await repo.list_by_session(session_id)
    return {"session_id": session_id, "trips": trips}
