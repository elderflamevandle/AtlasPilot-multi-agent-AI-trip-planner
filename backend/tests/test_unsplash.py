"""Tests for the Unsplash provider, by place / city / country.

- The mocked tests always run and verify query building + normalization.
- The `live` test runs only when UNSPLASH_ACCESS_KEY is set (skipped in CI),
  and hits the real Unsplash API.
"""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest

from app.images.providers import UnsplashProvider


def build_query(place: str, city: str = "", country: str = "") -> str:
    """Compose the search query the way the app queries per place."""
    return ", ".join(p for p in (place, city, country) if p).strip(", ")


# ---- query composition ------------------------------------------------------


@pytest.mark.parametrize(
    "place,city,country,expected",
    [
        ("Eiffel Tower", "Paris", "France", "Eiffel Tower, Paris, France"),
        ("Colosseum", "Rome", "", "Colosseum, Rome"),
        ("Kyoto", "", "", "Kyoto"),
    ],
)
def test_build_query(place, city, country, expected) -> None:
    assert build_query(place, city, country) == expected


# ---- mocked API (deterministic, always runs) --------------------------------


def _fake_unsplash_response() -> MagicMock:
    m = MagicMock()
    m.raise_for_status.return_value = None
    m.json.return_value = {
        "results": [
            {
                "urls": {"regular": "https://img/regular", "small": "https://img/small"},
                "user": {"name": "Ansel Adams"},
                "links": {"html": "https://unsplash.com/photos/abc"},
            }
        ]
    }
    return m


def test_unsplash_search_normalizes_and_sends_query() -> None:
    provider = UnsplashProvider("fake-key")
    query = build_query("Eiffel Tower", "Paris", "France")

    with patch("requests.get", return_value=_fake_unsplash_response()) as mock_get:
        results = provider.search(query, count=3)

    # The query + key reached the Unsplash endpoint correctly.
    args, kwargs = mock_get.call_args
    assert args[0] == "https://api.unsplash.com/search/photos"
    assert kwargs["params"]["query"] == "Eiffel Tower, Paris, France"
    assert kwargs["params"]["per_page"] == 3
    assert kwargs["headers"]["Authorization"] == "Client-ID fake-key"

    # Results are normalized to our ImageResult shape.
    assert len(results) == 1
    r = results[0]
    assert r.url == "https://img/regular"
    assert r.thumb == "https://img/small"
    assert "Ansel Adams" in r.credit and "Unsplash" in r.credit
    assert r.source_link == "https://unsplash.com/photos/abc"


# ---- live API (opt-in) ------------------------------------------------------


@pytest.mark.live
@pytest.mark.skipif(
    not os.getenv("UNSPLASH_ACCESS_KEY"), reason="needs UNSPLASH_ACCESS_KEY"
)
def test_unsplash_live_place_city_country() -> None:
    provider = UnsplashProvider(os.environ["UNSPLASH_ACCESS_KEY"])
    query = build_query("Eiffel Tower", "Paris", "France")
    results = provider.search(query, count=3)
    assert len(results) >= 1
    first = results[0]
    assert first.url.startswith("http")
    assert first.thumb.startswith("http")
    assert "Unsplash" in first.credit
