"""Tests for image providers and the /api/images endpoint."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.config import Settings
from app.images import providers


@pytest.fixture(autouse=True)
def _clear_cache():
    providers.clear_cache()
    yield
    providers.clear_cache()


def _settings(**over) -> Settings:
    base = dict(GROQ_API_KEY="x", IMAGE_PROVIDER="wikimedia")
    base.update(over)
    return Settings(_env_file=None, **{k.upper(): v for k, v in base.items()})


def _resp(payload: dict) -> MagicMock:
    m = MagicMock()
    m.raise_for_status.return_value = None
    m.json.return_value = payload
    return m


# ---- provider selection -----------------------------------------------------


def test_select_wikimedia_default() -> None:
    p = providers.select_provider(_settings())
    assert p.name == "wikimedia"


def test_select_unsplash_with_key() -> None:
    s = _settings(IMAGE_PROVIDER="unsplash", UNSPLASH_ACCESS_KEY="k")
    assert providers.select_provider(s).name == "unsplash"


def test_unsplash_without_key_falls_back() -> None:
    s = _settings(IMAGE_PROVIDER="unsplash")  # no key
    assert providers.select_provider(s).name == "wikimedia"


def test_pepxels_with_key() -> None:
    s = _settings(IMAGE_PROVIDER="pexels", PEXELS_API_KEY="k")
    assert providers.select_provider(s).name == "pexels"


# ---- normalization ----------------------------------------------------------


def test_unsplash_normalization() -> None:
    payload = {
        "results": [
            {
                "urls": {"regular": "http://img/r", "small": "http://img/s"},
                "user": {"name": "Jane"},
                "links": {"html": "http://unsplash/p"},
            }
        ]
    }
    with patch("requests.get", return_value=_resp(payload)):
        out = UnsplashProvider_search()
    assert out[0]["url"] == "http://img/r"
    assert out[0]["thumb"] == "http://img/s"
    assert "Jane" in out[0]["credit"]
    assert out[0]["source_link"] == "http://unsplash/p"


def UnsplashProvider_search():
    s = _settings(IMAGE_PROVIDER="unsplash", UNSPLASH_ACCESS_KEY="k")
    return providers.get_images(s, "Kyoto", 1)


def test_pexels_normalization() -> None:
    payload = {
        "photos": [
            {
                "src": {"large": "http://p/l", "medium": "http://p/m"},
                "photographer": "Bob",
                "url": "http://pexels/p",
            }
        ]
    }
    s = _settings(IMAGE_PROVIDER="pexels", PEXELS_API_KEY="k")
    with patch("requests.get", return_value=_resp(payload)):
        out = providers.get_images(s, "Rome", 1)
    assert out[0]["url"] == "http://p/l"
    assert "Bob" in out[0]["credit"]


def test_wikimedia_normalization() -> None:
    payload = {
        "query": {
            "pages": {
                "1": {
                    "imageinfo": [
                        {
                            "thumburl": "http://commons/thumb.jpg",
                            "url": "http://commons/full.jpg",
                            "descriptionurl": "http://commons/File:x",
                            "extmetadata": {"Artist": {"value": "<a>Alice</a>"}},
                        }
                    ]
                }
            }
        }
    }
    with patch("requests.get", return_value=_resp(payload)):
        out = providers.get_images(_settings(), "Paris", 1)
    assert out[0]["url"] == "http://commons/thumb.jpg"
    assert "Alice" in out[0]["credit"]  # HTML stripped
    assert "Wikimedia" in out[0]["credit"]


def test_failure_falls_back_to_wikimedia() -> None:
    s = _settings(IMAGE_PROVIDER="unsplash", UNSPLASH_ACCESS_KEY="k")
    wiki_payload = {
        "query": {"pages": {"1": {"imageinfo": [
            {"thumburl": "http://w/t.jpg", "descriptionurl": "http://w/p",
             "extmetadata": {}}]}}}
    }

    def _side_effect(url, *a, **k):
        if "unsplash" in url:
            raise RuntimeError("unsplash down")
        return _resp(wiki_payload)

    with patch("requests.get", side_effect=_side_effect):
        out = providers.get_images(s, "Kyoto", 1)
    assert out[0]["url"] == "http://w/t.jpg"


def test_cache_prevents_second_call() -> None:
    payload = {"query": {"pages": {"1": {"imageinfo": [
        {"thumburl": "http://w/t.jpg", "descriptionurl": "http://w/p",
         "extmetadata": {}}]}}}}
    with patch("requests.get", return_value=_resp(payload)) as mock_get:
        providers.get_images(_settings(), "Oslo", 1)
        providers.get_images(_settings(), "Oslo", 1)
    assert mock_get.call_count == 1


def test_empty_destination() -> None:
    assert providers.get_images(_settings(), "  ", 1) == []
