# Architecture

## System

```mermaid
graph LR
    subgraph Vercel
        FE["Next.js + Tailwind + shadcn/ui<br/>seed form · streaming chat · image gallery"]
    end
    subgraph Render
        API["FastAPI<br/>/health · /api/plan (SSE) · /api/images · /api/trips"]
        AG["LangGraph agent"]
        IMG["Image providers<br/>Unsplash · Pexels · Wikimedia"]
    end
    subgraph Supabase
        DB[("Postgres<br/>LangGraph checkpoints + trips")]
    end
    FE -->|HTTPS SSE| API
    API --> AG
    API --> IMG
    AG -->|AsyncPostgresSaver| DB
    API -->|trips CRUD| DB
```

## The agent graph

Ported from notebooks p4 (planner/executor) and p5 (Reflexion). Compiled with a
checkpointer for per-thread memory (`AsyncPostgresSaver` in prod, `InMemorySaver`
in tests/CLI).

```mermaid
graph TD
    START --> startup
    startup --> planner
    planner --> research_agent
    research_agent --> conditions_agent
    conditions_agent --> budget_agent
    budget_agent -->|check_results| replan
    budget_agent -->|check_results| draft
    replan --> planner
    draft --> reflexion_evaluate
    reflexion_evaluate -->|revise| draft
    reflexion_evaluate -->|accept| finalize
    finalize --> shutdown
    shutdown --> END
```

- **startup** — `perceive_text(goal)` → structured `TravelState`.
- **planner** — decomposes the goal into 2–3 `Task`s, each assigned to one executor.
- **research / conditions / budget executors** — ReAct agents over the three tools
  (`search_travel_info`, `get_destination_weather`, `estimate_trip_budget`). Tools
  return strings with machine-readable failure prefixes so executors never fabricate.
- **check_results** — replans once if a task failed or never ran.
- **draft** — synthesizes findings into a day-by-day itinerary.
- **reflexion_evaluate** — a *different* model scores the draft 1–5; below
  `REFLEXION_PASS_SCORE` (4) it revises, up to `REFLEXION_MAX_ATTEMPTS` (3).
- **finalize** — emits the itinerary, appending an honesty note if it never passed.

## Code map

```
backend/app/
  config.py            env/settings (pydantic-settings)
  main.py              FastAPI app + lifespan (DB connect, checkpointer swap)
  agent/
    schemas.py         TravelState, Task, Plan, TaskResult, AppState
    llm.py             ChatGroq factory (agent + evaluator models)
    tools.py           the 3 tools + ATLAS_TOOLS + failure prefixes
    graph.py           perception, nodes, routers, build_app, run_system
    cli.py             local runner
  api/
    plan.py            POST /api/plan (SSE) + friendly error mapping
    images.py          GET /api/images
    trips.py           POST/GET /api/trips
  images/providers.py  Unsplash / Pexels / Wikimedia + selection + cache
  db/database.py       pool, AsyncPostgresSaver, TripsRepo

frontend/src/
  lib/api.ts           typed client + SSE stream reader
  lib/session.ts       anonymous session id
  components/          Planner, SeedForm, ProgressTrail, Itinerary,
                       ChatPanel, DestinationGallery, Header, Hero, ui/*
```
