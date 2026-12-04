"""Show the images the app would render for a few itinerary places.

Calls the same get_images() the /api/images endpoint uses (so it respects
IMAGE_PROVIDER=unsplash + the key), then downloads each into
scripts/place_image_samples/ so you can open the folder and see them.

Usage (from backend/):
    python scripts/show_place_images.py   (via the venv interpreter)
"""

from __future__ import annotations

import re
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from app.config import get_settings
from app.images.providers import get_images

OUT = Path(__file__).parent / "place_image_samples"

# (place, destination) pairs like the per-day galleries send.
SAMPLES = [
    ("Eiffel Tower", "Paris, France"),
    ("Louvre Museum", "Paris, France"),
    ("Colosseum", "Rome, Italy"),
    ("Senso-ji Temple", "Tokyo, Japan"),
]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:50]


def main() -> int:
    settings = get_settings()
    print(f"IMAGE_PROVIDER = {settings.image_provider}")
    print(f"Unsplash key set = {bool(settings.unsplash_access_key)}\n")

    OUT.mkdir(parents=True, exist_ok=True)
    saved = 0
    for place, dest in SAMPLES:
        query = f"{place} {dest}"
        imgs = get_images(settings, query, count=1)
        if not imgs:
            print(f"{place}: no image")
            continue
        img = imgs[0]
        print(f"{place}: {img['credit']}")
        print(f"   {img['url'][:80]}")
        try:
            r = requests.get(img["url"], timeout=20)
            r.raise_for_status()
            dest_path = OUT / f"{slug(place)}.jpg"
            dest_path.write_bytes(r.content)
            saved += 1
            print(f"   saved -> {dest_path.name}")
        except Exception as exc:
            print(f"   download failed: {exc}")
    print(f"\nSaved {saved} image(s) in {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
