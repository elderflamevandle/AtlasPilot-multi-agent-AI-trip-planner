"""The three domain tools, ported from notebooks p2/p3.

Design contract preserved from the notebooks: every tool returns a **string**,
and failure modes are signalled with machine-readable prefixes (e.g.
``SEARCH_TOOL_FAILURE``). The executor prompts teach the agents to recognize
those prefixes and refuse to fabricate answers, so the prefixes must stay stable.

MCP has been dropped for Phase 0 — these are plain LangChain ``@tool`` functions
fed directly to the executors. Each tool is a thin wrapper over a private
``_impl`` so the logic stays testable without the tool-decorator machinery.
"""

from __future__ import annotations

from typing import Optional

import requests
from langchain_core.tools import tool

# ---- Shared constants -------------------------------------------------------

TIMEOUT = 15  # seconds, for all outbound HTTP

# Open-Meteo (no API key required). The notebooks referenced both GEOCODE_URL
# and OPEN_METEO_GEOCODE_URL inconsistently; reconciled here to one constant.
GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# Failure-prefix contract (do not change the strings).
SEARCH_INPUT_ERROR = "SEARCH_INPUT_ERROR"
SEARCH_TOOL_FAILURE = "SEARCH_TOOL_FAILURE"
BUDGET_INPUT_ERROR = "BUDGET_INPUT_ERROR"
WEATHER_INPUT_ERROR = "WEATHER_INPUT_ERROR"
WEATHER_TOOL_FAILURE = "WEATHER_TOOL_FAILURE"
AMBIGUOUS_LOCATION = "AMBIGUOUS_LOCATION"
LOCATION_NOT_FOUND = "LOCATION_NOT_FOUND"


# ---- Tool 1: web search -----------------------------------------------------


def _search_impl(query: str, max_results: int = 5) -> str:
    """Web search via DuckDuckGo (ddgs). Returns a formatted result string."""
    if not query or not query.strip():
        return f"{SEARCH_INPUT_ERROR}: query was empty."

    max_results = max(1, min(int(max_results), 8))

    try:
        from ddgs import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query.strip(), max_results=max_results))
    except Exception as exc:  # network / backend failure
        return f"{SEARCH_TOOL_FAILURE}: {exc}"

    if not results:
        return f"{SEARCH_TOOL_FAILURE}: no results for query '{query}'."

    lines = []
    for i, r in enumerate(results, start=1):
        title = r.get("title", "").strip()
        body = r.get("body", "").strip()
        href = r.get("href", "").strip()
        lines.append(f"{i}. {title}\n   {body}\n   {href}")
    return "\n".join(lines)


def _budget_impl(
    total_budget_usd: float,
    num_days: int,
    num_travelers: int = 1,
    flight_cost_per_person_usd: float = 0.0,
    nightly_lodging_usd: float = 0.0,
) -> str:
    """Pure-math budget feasibility check. No network."""
    if total_budget_usd <= 0 or num_days <= 0 or num_travelers <= 0:
        return (
            f"{BUDGET_INPUT_ERROR}: total_budget_usd, num_days and num_travelers "
            "must all be positive."
        )
    if flight_cost_per_person_usd < 0 or nightly_lodging_usd < 0:
        return f"{BUDGET_INPUT_ERROR}: cost inputs cannot be negative."

    total_flights = flight_cost_per_person_usd * num_travelers
    total_lodging = nightly_lodging_usd * num_days
    fixed_costs = total_flights + total_lodging
    discretionary = total_budget_usd - fixed_costs
    per_person_per_day = discretionary / (num_travelers * num_days)

    if discretionary < 0:
        verdict = "NOT FEASIBLE"
    elif per_person_per_day < 30:
        verdict = "VERY TIGHT"
    elif per_person_per_day < 75:
        verdict = "BUDGET BUT WORKABLE"
    elif per_person_per_day < 200:
        verdict = "COMFORTABLE"
    else:
        verdict = "GENEROUS"

    return (
        f"Budget verdict: {verdict}\n"
        f"- Total budget: ${total_budget_usd:,.0f} for {num_travelers} traveler(s), "
        f"{num_days} day(s)\n"
        f"- Flights (all travelers): ${total_flights:,.0f}\n"
        f"- Lodging (all nights): ${total_lodging:,.0f}\n"
        f"- Remaining discretionary: ${discretionary:,.0f}\n"
        f"- Per person per day: ${per_person_per_day:,.2f}"
    )


def _weather_impl(city: str, start_date: str = "", end_date: str = "") -> str:
    """Climate/weather lookup via Open-Meteo geocode + forecast."""
    if not city or not city.strip():
        return f"{WEATHER_INPUT_ERROR}: city was empty."

    city = city.strip()

    # --- Geocode ---
    try:
        resp = requests.get(
            GEOCODE_URL,
            params={"name": city, "count": 10, "language": "en", "format": "json"},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        geo = resp.json()
    except Exception as exc:
        return f"{WEATHER_TOOL_FAILURE}: geocoding failed ({exc})."

    matches = geo.get("results") or []
    if not matches:
        return f"{LOCATION_NOT_FOUND}: could not geocode '{city}'."

    # Prefer exact prefix matches on the city name.
    prefix = [m for m in matches if str(m.get("name", "")).lower().startswith(city.lower())]
    candidates = prefix or matches

    if len(candidates) > 1:
        # Population-dominance rule: if one candidate dominates, pick it;
        # otherwise flag ambiguity so the agent asks the user.
        pops = sorted(
            (c.get("population") or 0 for c in candidates), reverse=True
        )
        top = pops[0]
        second = pops[1] if len(pops) > 1 else 0
        if top == 0 or top < second * 3:
            options = ", ".join(
                f"{c.get('name')} ({c.get('country_code', '?')})"
                for c in candidates[:5]
            )
            return f"{AMBIGUOUS_LOCATION}: '{city}' could be: {options}."
        chosen = max(candidates, key=lambda c: c.get("population") or 0)
    else:
        chosen = candidates[0]

    lat = chosen.get("latitude")
    lon = chosen.get("longitude")
    resolved = f"{chosen.get('name')}, {chosen.get('country', '')}".strip(", ")

    # --- Forecast ---
    try:
        params = {
            "latitude": lat,
            "longitude": lon,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum",
            "timezone": "auto",
            "forecast_days": 16,
        }
        resp = requests.get(FORECAST_URL, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        fc = resp.json()
    except Exception as exc:
        return f"{WEATHER_TOOL_FAILURE}: forecast failed ({exc})."

    daily = fc.get("daily") or {}
    dates = daily.get("time") or []
    tmax = daily.get("temperature_2m_max") or []
    tmin = daily.get("temperature_2m_min") or []
    precip = daily.get("precipitation_sum") or []

    if not dates:
        return f"{WEATHER_TOOL_FAILURE}: no forecast data for {resolved}."

    lines = [f"Weather outlook for {resolved} (next {len(dates)} days):"]
    for i, d in enumerate(dates):
        hi = tmax[i] if i < len(tmax) else "?"
        lo = tmin[i] if i < len(tmin) else "?"
        pr = precip[i] if i < len(precip) else "?"
        lines.append(f"- {d}: high {hi}°C / low {lo}°C, precip {pr} mm")
    if start_date or end_date:
        lines.append(
            f"(Requested window: {start_date or '?'} to {end_date or '?'}; "
            "forecast horizon is ~16 days, climate norms apply beyond that.)"
        )
    return "\n".join(lines)


# ---- LangChain tool wrappers ------------------------------------------------


@tool
def search_travel_info(query: str, max_results: int = 5) -> str:
    """Search the web for current travel information (attractions, flights,
    hotels, restaurants, events). Use for anything requiring up-to-date facts."""
    return _search_impl(query, max_results)


@tool
def estimate_trip_budget(
    total_budget_usd: float,
    num_days: int,
    num_travelers: int = 1,
    flight_cost_per_person_usd: float = 0.0,
    nightly_lodging_usd: float = 0.0,
) -> str:
    """Estimate whether a trip budget is realistic. Returns a feasibility
    verdict and a per-person-per-day discretionary figure."""
    return _budget_impl(
        total_budget_usd,
        num_days,
        num_travelers,
        flight_cost_per_person_usd,
        nightly_lodging_usd,
    )


@tool
def get_destination_weather(
    city: str, start_date: str = "", end_date: str = ""
) -> str:
    """Get the weather / climate outlook for a destination city. Resolves
    ambiguous place names and returns a daily forecast (Open-Meteo, no key)."""
    return _weather_impl(city, start_date, end_date)


ATLAS_TOOLS = [search_travel_info, estimate_trip_budget, get_destination_weather]
