"""Local dev entrypoint.

Running `uvicorn app.main:app` directly on Windows fails against Postgres,
because uvicorn creates the asyncio event loop before importing the app — so the
ProactorEventLoop is already in place and psycopg's async pool can't use it.

This launcher sets the selector-loop policy FIRST, then starts uvicorn
programmatically, so the async Postgres driver works on Windows. On Linux
(Render) it's a no-op and the Dockerfile keeps using uvicorn directly.

Usage (from backend/):
    .\.venv\Scripts\python.exe run.py
"""

from __future__ import annotations

import os

from app.platform_compat import ensure_selector_event_loop

ensure_selector_event_loop()

import uvicorn  # noqa: E402  (must come after the loop policy is set)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, reload=False)
