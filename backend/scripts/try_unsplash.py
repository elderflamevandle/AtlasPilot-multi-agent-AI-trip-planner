"""Manual live check of the Unsplash provider.

Exercises the same code path the app uses (app.images.providers), querying by
place + city/country the way the per-day galleries do. It prints the results AND
downloads each image into scripts/unsplash_samples/ so you can open the folder
and see whether it actually worked.

Usage (PowerShell), from the backend/ folder:

    # either put UNSPLASH_ACCESS_KEY in .env, or set it inline:
    $env:UNSPLASH_ACCESS_KEY = "your-unsplash-access-key"
    .\.venv\Scripts\python.exe scripts\try_unsplash.py

Optionally pass your own queries:

    .\.venv\Scripts\python.exe scripts\try_unsplash.py "Senso-ji, Tokyo, Japan"

Needs network and a valid Access Key. Not run in CI.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import requests

# Load backend/.env if present, so UNSPLASH_ACCESS_KEY can live there.
try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

from app.images.providers import UnsplashProvider

OUT_DIR = Path(__file__).parent / "unsplash_samples"


def build_query(place: str, city: str = "", country: str = "") -> str:
    return ", ".join(p for p in (place, city, country) if p).strip(", ")


DEFAULT_SAMPLES = [
    ("Eiffel Tower", "Paris", "France"),
    ("Colosseum", "Rome", "Italy"),
    ("Senso-ji Temple", "Tokyo", "Japan"),
    ("Gateway of India", "Mumbai", "India"),
]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:50]


def _download(url: str, dest: Path) -> bool:
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        dest.write_bytes(r.content)
        return True
    except Exception as exc:
        print(f"     (download failed: {exc})")
        return False


def main() -> int:
    key = os.environ.get("UNSPLASH_ACCESS_KEY")
    if not key:
        print("ERROR: UNSPLASH_ACCESS_KEY is not set (in .env or the environment).")
        return 1

    provider = UnsplashProvider(key)

    if len(sys.argv) > 1:
        queries = sys.argv[1:]
    else:
        queries = [build_query(p, c, co) for (p, c, co) in DEFAULT_SAMPLES]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Saving images into: {OUT_DIR}\n")

    saved = 0
    for q in queries:
        print(f"=== query: {q!r} ===")
        try:
            results = provider.search(q, count=3)
        except Exception as exc:
            print(f"  FAILED: {exc}\n")
            continue
        if not results:
            print("  (no results)\n")
            continue
        for i, r in enumerate(results, 1):
            print(f"  {i}. {r.credit}")
            print(f"     {r.url}")
            dest = OUT_DIR / f"{_slug(q)}_{i}.jpg"
            if _download(r.url, dest):
                saved += 1
                print(f"     saved -> {dest.name}")
        print()

    print(f"Done. {saved} image(s) saved in {OUT_DIR}")
    if saved:
        print("Open that folder to view them.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
