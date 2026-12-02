"""Tests for the three agent tools. No live network in CI."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.agent import tools


# ---- Budget (pure math) -----------------------------------------------------


def test_budget_input_error_on_nonpositive() -> None:
    assert tools._budget_impl(0, 5).startswith(tools.BUDGET_INPUT_ERROR)
    assert tools._budget_impl(1000, 0).startswith(tools.BUDGET_INPUT_ERROR)
    assert tools._budget_impl(1000, 5, 0).startswith(tools.BUDGET_INPUT_ERROR)


def test_budget_negative_costs_error() -> None:
    out = tools._budget_impl(1000, 5, 1, flight_cost_per_person_usd=-10)
    assert out.startswith(tools.BUDGET_INPUT_ERROR)


def test_budget_not_feasible() -> None:
    out = tools._budget_impl(
        100, 5, 1, flight_cost_per_person_usd=500, nightly_lodging_usd=100
    )
    assert "NOT FEASIBLE" in out


@pytest.mark.parametrize(
    "budget,days,expected",
    [
        (200, 4, "BUDGET BUT WORKABLE"),  # 50/day
        (100, 4, "VERY TIGHT"),            # 25/day
        (600, 4, "COMFORTABLE"),           # 150/day
        (1200, 4, "GENEROUS"),             # 300/day
    ],
)
def test_budget_verdict_bands(budget, days, expected) -> None:
    out = tools._budget_impl(budget, days, 1)
    assert expected in out


# ---- Search -----------------------------------------------------------------


def test_search_empty_query() -> None:
    assert tools._search_impl("").startswith(tools.SEARCH_INPUT_ERROR)


def test_search_success() -> None:
    fake = MagicMock()
    fake.__enter__.return_value.text.return_value = [
        {"title": "Paris Guide", "body": "Great city", "href": "http://x"},
    ]
    with patch("ddgs.DDGS", return_value=fake):
        out = tools._search_impl("things to do in Paris")
    assert "Paris Guide" in out
    assert "http://x" in out


def test_search_backend_failure() -> None:
    with patch("ddgs.DDGS", side_effect=RuntimeError("boom")):
        out = tools._search_impl("anything")
    assert out.startswith(tools.SEARCH_TOOL_FAILURE)


def test_search_empty_results() -> None:
    fake = MagicMock()
    fake.__enter__.return_value.text.return_value = []
    with patch("ddgs.DDGS", return_value=fake):
        out = tools._search_impl("obscure query")
    assert out.startswith(tools.SEARCH_TOOL_FAILURE)


# ---- Weather ----------------------------------------------------------------


def _mock_response(payload: dict) -> MagicMock:
    m = MagicMock()
    m.raise_for_status.return_value = None
    m.json.return_value = payload
    return m


def test_weather_empty_city() -> None:
    assert tools._weather_impl("").startswith(tools.WEATHER_INPUT_ERROR)


def test_weather_location_not_found() -> None:
    with patch("requests.get", return_value=_mock_response({"results": []})):
        out = tools._weather_impl("Zzxyland")
    assert out.startswith(tools.LOCATION_NOT_FOUND)


def test_weather_ambiguous() -> None:
    geo = {
        "results": [
            {"name": "Springfield", "country_code": "US", "country": "United States",
             "population": 100000, "latitude": 1, "longitude": 1},
            {"name": "Springfield", "country_code": "US", "country": "United States",
             "population": 90000, "latitude": 2, "longitude": 2},
        ]
    }
    with patch("requests.get", return_value=_mock_response(geo)):
        out = tools._weather_impl("Springfield")
    assert out.startswith(tools.AMBIGUOUS_LOCATION)


def test_weather_success() -> None:
    geo = {
        "results": [
            {"name": "Paris", "country": "France", "country_code": "FR",
             "population": 2000000, "latitude": 48.85, "longitude": 2.35},
        ]
    }
    forecast = {
        "daily": {
            "time": ["2026-10-10", "2026-10-11"],
            "temperature_2m_max": [18, 19],
            "temperature_2m_min": [10, 11],
            "precipitation_sum": [0, 2],
        }
    }
    with patch(
        "requests.get",
        side_effect=[_mock_response(geo), _mock_response(forecast)],
    ):
        out = tools._weather_impl("Paris", "2026-10-10", "2026-10-11")
    assert "Paris, France" in out
    assert "2026-10-10" in out


def test_weather_geocode_http_failure() -> None:
    with patch("requests.get", side_effect=RuntimeError("timeout")):
        out = tools._weather_impl("Paris")
    assert out.startswith(tools.WEATHER_TOOL_FAILURE)


def test_atlas_tools_registered() -> None:
    names = {t.name for t in tools.ATLAS_TOOLS}
    assert names == {
        "search_travel_info",
        "estimate_trip_budget",
        "get_destination_weather",
    }
