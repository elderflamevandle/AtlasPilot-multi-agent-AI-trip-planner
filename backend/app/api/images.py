"""The /api/images endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.config import get_settings
from app.images.providers import get_images

router = APIRouter(prefix="/api", tags=["images"])


@router.get("/images")
def images(
    destination: str = Query(..., min_length=1, max_length=200),
    count: int = Query(6, ge=1, le=12),
) -> dict:
    results = get_images(get_settings(), destination, count)
    return {"destination": destination, "provider": get_settings().image_provider, "images": results}
