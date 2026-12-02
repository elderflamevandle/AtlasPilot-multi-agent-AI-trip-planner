"""Platform compatibility shims.

On Windows, asyncio defaults to the ProactorEventLoop, which psycopg's async
mode cannot use (it requires a selector-based loop). Setting the selector policy
makes the async Postgres driver work locally on Windows. On Linux (Render) this
is a no-op, so it is safe to call unconditionally at startup.
"""

from __future__ import annotations

import asyncio
import sys


def ensure_selector_event_loop() -> None:
    if sys.platform == "win32":
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception:
            pass
