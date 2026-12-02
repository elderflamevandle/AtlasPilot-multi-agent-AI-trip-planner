"""Supabase Postgres integration.

Owns three things:

* an async psycopg connection pool against the Supabase ``SUPABASE_DB_URL``;
* the LangGraph ``AsyncPostgresSaver`` checkpointer (per-thread agent memory),
  created from that pool and ``.setup()``-run once on startup;
* a tiny trips repository.

Lifecycle is driven from the FastAPI lifespan (see ``app.main``), not from
module import, so the app can boot without a database for tests and the
image-only paths.

Connection string guidance:
* Direct (long-lived service like Render): ``...:5432/postgres``
* Pooler (serverless): ``...:6543/postgres?sslmode=require``
"""

from __future__ import annotations

import json
from typing import Any, Optional

from psycopg_pool import AsyncConnectionPool

try:
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except Exception:  # pragma: no cover - import guard for environments without it
    AsyncPostgresSaver = None  # type: ignore


class Database:
    """Holds the pool and checkpointer for the app's lifetime."""

    def __init__(self, db_url: str) -> None:
        self.db_url = db_url
        self.pool: Optional[AsyncConnectionPool] = None
        self.checkpointer = None

    async def connect(self) -> None:
        if not self.db_url:
            raise RuntimeError("SUPABASE_DB_URL is not set; cannot connect to Postgres.")
        # autocommit is required by the checkpointer's setup/migrations.
        self.pool = AsyncConnectionPool(
            conninfo=self.db_url,
            max_size=10,
            open=False,
            kwargs={"autocommit": True, "prepare_threshold": 0},
        )
        await self.pool.open(wait=True)

        if AsyncPostgresSaver is not None:
            self.checkpointer = AsyncPostgresSaver(self.pool)  # type: ignore[arg-type]
            await self.checkpointer.setup()  # idempotent; creates checkpoint tables
        await self._ensure_trips_table()

    async def disconnect(self) -> None:
        if self.pool is not None:
            await self.pool.close()
            self.pool = None
            self.checkpointer = None

    async def _ensure_trips_table(self) -> None:
        assert self.pool is not None
        # Execute statements one at a time: the Supabase pooler uses prepared
        # statements, which reject multiple commands in a single execute().
        statements = [
            """
            create table if not exists trips (
                id uuid primary key default gen_random_uuid(),
                session_id text not null,
                thread_id text not null,
                destination text,
                form_payload jsonb not null default '{}'::jsonb,
                created_at timestamptz not null default now()
            )
            """,
            "create index if not exists trips_session_id_idx on trips (session_id)",
            "create index if not exists trips_thread_id_idx on trips (thread_id)",
        ]
        async with self.pool.connection() as conn:
            for stmt in statements:
                await conn.execute(stmt)


class TripsRepo:
    """CRUD for the ``trips`` table."""

    def __init__(self, pool: AsyncConnectionPool) -> None:
        self.pool = pool

    async def create(
        self,
        session_id: str,
        thread_id: str,
        destination: Optional[str],
        form_payload: dict[str, Any],
    ) -> dict[str, Any]:
        async with self.pool.connection() as conn:
            cur = await conn.execute(
                """
                insert into trips (session_id, thread_id, destination, form_payload)
                values (%s, %s, %s, %s)
                returning id, session_id, thread_id, destination, form_payload, created_at
                """,
                (session_id, thread_id, destination, json.dumps(form_payload)),
            )
            row = await cur.fetchone()
        return _row_to_trip(row)

    async def list_by_session(self, session_id: str) -> list[dict[str, Any]]:
        async with self.pool.connection() as conn:
            cur = await conn.execute(
                """
                select id, session_id, thread_id, destination, form_payload, created_at
                from trips where session_id = %s order by created_at desc
                """,
                (session_id,),
            )
            rows = await cur.fetchall()
        return [_row_to_trip(r) for r in rows]


def _row_to_trip(row) -> dict[str, Any]:
    payload = row[4]
    if isinstance(payload, str):
        payload = json.loads(payload)
    return {
        "id": str(row[0]),
        "session_id": row[1],
        "thread_id": row[2],
        "destination": row[3],
        "form_payload": payload,
        "created_at": row[5].isoformat() if row[5] else None,
    }
