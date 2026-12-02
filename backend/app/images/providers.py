"""Pluggable destination-image providers.

Three implementations are selectable via the ``IMAGE_PROVIDER`` setting:

* ``unsplash``  — Unsplash Search API (needs ``UNSPLASH_ACCESS_KEY``)
* ``pexels``    — Pexels Search API (needs ``PEXELS_API_KEY``)
* ``wikimedia`` — Wikimedia Commons (no key)

All providers return a list of ``ImageResult`` with the same shape so the
frontend does not care which source is active. If a keyed provider is selected
but has no key configured, we transparently fall back to Wikimedia so the
gallery still renders.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from typing import Optional, Protocol

import requests

from app.config import Settings

TIMEOUT = 15


@dataclass
class ImageResult:
    url: str          # full-size / regular image
    thumb: str        # thumbnail
    credit: str       # photographer / source attribution text
    source_link: str  # link back to the source page (required by TOS)

    def to_dict(self) -> dict:
        return asdict(self)


class ImageProvider(Protocol):
    name: str

    def search(self, destination: str, count: int) -> list[ImageResult]: ...


# ---- Unsplash ---------------------------------------------------------------


class UnsplashProvider:
    name = "unsplash"

    def __init__(self, access_key: str) -> None:
        self.access_key = access_key

    def search(self, destination: str, count: int) -> list[ImageResult]:
        resp = requests.get(
            "https://api.unsplash.com/search/photos",
            params={"query": destination, "per_page": count, "orientation": "landscape"},
            headers={"Authorization": f"Client-ID {self.access_key}"},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        results = []
        for p in resp.json().get("results", [])[:count]:
            user = p.get("user", {}) or {}
            results.append(
                ImageResult(
                    url=p.get("urls", {}).get("regular", ""),
                    thumb=p.get("urls", {}).get("small", ""),
                    credit=f"Photo by {user.get('name', 'Unknown')} on Unsplash",
                    source_link=p.get("links", {}).get("html", "https://unsplash.com"),
                )
            )
        return results


# ---- Pexels -----------------------------------------------------------------


class PexelsProvider:
    name = "pexels"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def search(self, destination: str, count: int) -> list[ImageResult]:
        resp = requests.get(
            "https://api.pexels.com/v1/search",
            params={"query": destination, "per_page": count, "orientation": "landscape"},
            headers={"Authorization": self.api_key},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        results = []
        for p in resp.json().get("photos", [])[:count]:
            src = p.get("src", {}) or {}
            results.append(
                ImageResult(
                    url=src.get("large", src.get("original", "")),
                    thumb=src.get("medium", src.get("small", "")),
                    credit=f"Photo by {p.get('photographer', 'Unknown')} on Pexels",
                    source_link=p.get("url", "https://pexels.com"),
                )
            )
        return results


# ---- Wikimedia (no key) -----------------------------------------------------


class WikimediaProvider:
    name = "wikimedia"

    def search(self, destination: str, count: int) -> list[ImageResult]:
        # Use the generator search over files in Commons with image info.
        resp = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrsearch": f"{destination} city",
                "gsrnamespace": 6,  # File namespace
                "gsrlimit": count,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 1000,
            },
            headers={"User-Agent": "AtlasPilot/0.1 (travel planner)"},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        pages = (resp.json().get("query", {}) or {}).get("pages", {}) or {}
        results = []
        for page in list(pages.values())[:count]:
            infos = page.get("imageinfo") or []
            if not infos:
                continue
            info = infos[0]
            meta = info.get("extmetadata", {}) or {}
            artist = (meta.get("Artist", {}) or {}).get("value", "Wikimedia Commons")
            # Strip any HTML tags in the artist field.
            import re

            artist = re.sub(r"<[^>]+>", "", artist).strip() or "Wikimedia Commons"
            results.append(
                ImageResult(
                    url=info.get("thumburl") or info.get("url", ""),
                    thumb=info.get("thumburl") or info.get("url", ""),
                    credit=f"{artist} (Wikimedia Commons)",
                    source_link=info.get("descriptionurl", "https://commons.wikimedia.org"),
                )
            )
        return results


# ---- Selection + caching ----------------------------------------------------


def select_provider(settings: Settings) -> ImageProvider:
    """Return the configured provider, falling back to Wikimedia if a keyed
    provider has no key."""
    choice = settings.image_provider
    if choice == "unsplash" and settings.unsplash_access_key:
        return UnsplashProvider(settings.unsplash_access_key)
    if choice == "pexels" and settings.pexels_api_key:
        return PexelsProvider(settings.pexels_api_key)
    return WikimediaProvider()


_CACHE: dict[str, tuple[float, list[dict]]] = {}
_CACHE_TTL = 60 * 60  # 1 hour


def get_images(settings: Settings, destination: str, count: int = 6) -> list[dict]:
    """Fetch (and cache) normalized images for a destination."""
    destination = (destination or "").strip()
    if not destination:
        return []

    provider = select_provider(settings)
    key = f"{provider.name}:{destination.lower()}:{count}"
    now = time.time()
    cached = _CACHE.get(key)
    if cached and now - cached[0] < _CACHE_TTL:
        return cached[1]

    try:
        results = provider.search(destination, count)
    except Exception:
        # On provider failure, try Wikimedia as a last resort (unless already it).
        if provider.name != "wikimedia":
            try:
                results = WikimediaProvider().search(destination, count)
            except Exception:
                results = []
        else:
            results = []

    payload = [r.to_dict() for r in results]
    _CACHE[key] = (now, payload)
    return payload


def clear_cache() -> None:
    _CACHE.clear()
