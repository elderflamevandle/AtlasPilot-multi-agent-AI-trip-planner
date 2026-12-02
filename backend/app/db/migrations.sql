-- AtlasPilot schema migration (Phase 0).
-- Run once against your Supabase Postgres (SQL editor or psql).
-- The LangGraph checkpoint tables are created automatically by
-- AsyncPostgresSaver.setup(); this file only owns the application tables.

create table if not exists trips (
    id            uuid primary key default gen_random_uuid(),
    session_id    text not null,
    thread_id     text not null,
    destination   text,
    form_payload  jsonb not null default '{}'::jsonb,
    created_at    timestamptz not null default now()
);

create index if not exists trips_session_id_idx on trips (session_id);
create index if not exists trips_thread_id_idx  on trips (thread_id);
