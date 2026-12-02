"""FastAPI application entry point.

On startup, if ``SUPABASE_DB_URL`` is set, we connect to Postgres, run the
LangGraph checkpointer setup, and swap the shared agent graph to use that
checkpointer (per-thread memory that survives restarts). Without a DB URL the
app still boots and the agent uses an in-memory checkpointer; only the /api/trips
endpoints require the database.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

from app.platform_compat import ensure_selector_event_loop

# Must run before the event loop is created (Windows + async psycopg).
ensure_selector_event_loop()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.graph import build_app, get_default_app, set_default_app
from app.api.images import router as images_router
from app.api.plan import router as plan_router
from app.api.trips import router as trips_router
from app.config import get_settings
from app.db.database import Database

logger = logging.getLogger("atlaspilot")


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.db = None

    if settings.apply_langsmith_env():
        logger.info("LangSmith tracing enabled (project=%s).", settings.langsmith_project)

    if settings.supabase_db_url:
        db = Database(settings.supabase_db_url)
        try:
            await db.connect()
            app.state.db = db
            # Rebuild the shared graph with the Postgres checkpointer.
            set_default_app(build_app(checkpointer=db.checkpointer))
            logger.info("Connected to Supabase Postgres; using Postgres checkpointer.")
        except Exception as exc:  # degrade gracefully to in-memory
            logger.warning("Database unavailable (%s); using in-memory memory.", exc)
            app.state.db = None
            get_default_app()  # ensure an in-memory graph exists
    else:
        logger.info("SUPABASE_DB_URL not set; using in-memory memory.")

    try:
        yield
    finally:
        if app.state.db is not None:
            await app.state.db.disconnect()


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="AtlasPilot API",
        version="0.1.0",
        description="Travel planning agent backend (Phase 0).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        """Liveness probe used by Render and local smoke tests."""
        return {"status": "ok"}

    app.include_router(plan_router)
    app.include_router(images_router)
    app.include_router(trips_router)

    return app


app = create_app()
