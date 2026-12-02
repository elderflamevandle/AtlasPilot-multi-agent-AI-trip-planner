"""Command-line runner for the agent, for local smoke testing.

Usage:
    python -m app.agent.cli "Plan a 5-day relaxed trip to Paris, $2500, museums and cafes"
"""

from __future__ import annotations

import asyncio
import sys

from app.agent.graph import run_system

# Windows consoles default to cp1252, which chokes on characters the LLM emits
# (e.g. non-breaking hyphens). Force UTF-8 so printing never crashes.
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
except Exception:
    pass


async def _main(goal: str) -> None:
    result = await run_system(goal, thread_id="cli")
    print("\n=== ITINERARY ===\n")
    print(result["text"])
    print("\n=== META ===")
    print("destination:", (result.get("perception") or {}).get("destination"))
    print("reflexion_score:", result.get("reflexion_score"))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print('Usage: python -m app.agent.cli "<trip request>"')
        raise SystemExit(1)
    asyncio.run(_main(sys.argv[1]))
