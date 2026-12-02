# AtlasPilot — Multi-Agent AI Trip Planner

> Describe a trip in plain language. A multi-agent AI pipeline researches real
> options, checks the weather and your budget, drafts a day-by-day itinerary,
> reviews its own work, and shows you what the destination actually looks like.

### ▶ Live demo

**https://atlas-pilot-multi-agent-ai-trip-pla-six.vercel.app**

> The backend runs on a small cloud instance, so the **first** request after a
> period of inactivity can take up to a minute to wake up, and a full plan takes
> roughly 1–4 minutes (the agent makes several sequential LLM calls and reviews
> its own draft). Watch the live progress trail while it works.

<p>
  <img alt="Frontend: Next.js" src="https://img.shields.io/badge/frontend-Next.js%2015-black" />
  <img alt="Backend: FastAPI" src="https://img.shields.io/badge/backend-FastAPI-009485" />
  <img alt="Agent: LangGraph" src="https://img.shields.io/badge/agent-LangGraph-1c3c3c" />
  <img alt="LLM: Groq" src="https://img.shields.io/badge/LLM-Groq-f55036" />
  <img alt="DB: Supabase" src="https://img.shields.io/badge/db-Supabase-3ecf8e" />
</p>

---

## Table of contents

- [What it does](#what-it-does)
- [How it works (system architecture)](#how-it-works-system-architecture)
- [The agent pipeline](#the-agent-pipeline)
- [What happens on one request (sequence)](#what-happens-on-one-request-sequence)
- [Observability with LangSmith](#observability-with-langsmith)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Run it locally](#run-it-locally)
- [Environment variables](#environment-variables)
- [Deployment](#deployment)
- [Testing](#testing)
- [Design decisions](#design-decisions)
- [Roadmap (Phase 1)](#roadmap-phase-1)

---

## What it does

AtlasPilot turns a short trip description into a concrete, realistic plan.

1. **You describe the trip** — a structured form (destination, dates, budget,
   interests, travellers, pace) composes a natural-language request. You can then
   keep refining it by chat.
2. **A team of specialist agents does the legwork** — a planner breaks the goal
   into tasks and hands them to a *research* agent (web search), a *conditions*
   agent (weather), and a *budget* agent (feasibility math).
3. **The agent writes and then reviews its own itinerary** — a draft is produced,
   a separate "reviewer" model scores it 1–5, and the plan is revised until it
   passes (or the review budget is spent).
4. **You see the destination** — a photo gallery for the destination loads
   alongside the itinerary.
5. **Your session is remembered** — follow-up chat messages refine the *same*
   trip, and plans are saved per browser session.

Key features:

- **Streaming progress** — every stage ("Researching…", "Checking the weather…",
  "Drafting your itinerary…", "Reviewing the draft…") streams live over
  Server-Sent Events, so the UI is never a frozen spinner.
- **Honest tools** — each tool returns machine-readable failure markers, and the
  agents are instructed to report "couldn't retrieve this" rather than fabricate.
- **Destination images** — pluggable providers (Unsplash, Pexels, or Wikimedia),
  selectable by one env var, with a no-key Wikimedia fallback.
- **Session memory** — per-thread conversation state persisted in Postgres.

---

## How it works (system architecture)

Three deployables share one database:

```mermaid
graph LR
    user([User's browser])

    subgraph Vercel["Vercel"]
        FE["Next.js frontend<br/>App Router · Tailwind · shadcn/ui<br/>seed form · streaming chat · image gallery"]
    end

    subgraph Render["Render"]
        API["FastAPI backend"]
        AG["LangGraph agent<br/>planner → executors → reflexion"]
        IMG["Image provider layer<br/>Unsplash · Pexels · Wikimedia"]
        API --> AG
        API --> IMG
    end

    subgraph Supabase["Supabase"]
        DB[("Postgres<br/>LangGraph checkpoints<br/>+ trips table")]
    end

    ext1["Groq LLM API"]
    ext2["Open-Meteo · DuckDuckGo"]
    ext3["Image APIs"]
    ext4["LangSmith<br/>(optional tracing)"]

    user -->|HTTPS| FE
    FE -->|"POST /api/plan (SSE)<br/>GET /api/images<br/>POST/GET /api/trips"| API
    AG -->|chat completions| ext1
    AG -->|tool calls| ext2
    IMG --> ext3
    AG -. "traces (when enabled)" .-> ext4
    AG -->|AsyncPostgresSaver| DB
    API -->|trips CRUD| DB
```

| Layer | Hosted on | Responsibility |
|-------|-----------|----------------|
| **Frontend** (`/frontend`) | Vercel | Next.js UI: the seed form, live progress, itinerary rendering, chat refinement, and the destination image gallery. |
| **Backend** (`/backend`) | Render | FastAPI app that wraps the LangGraph agent and exposes `/api/plan` (SSE), `/api/images`, and `/api/trips`. |
| **Database** | Supabase | Postgres holding LangGraph checkpoint tables (per-session memory) and a `trips` table for saved sessions. |
| **Notebooks** (`/notebooks`) | — | The original research notebooks the agent was ported from. Kept for reference; not part of the running app. |

---

## The agent pipeline

The agent is a [LangGraph](https://langchain-ai.github.io/langgraph/) state machine.
It follows a **plan → execute → draft → self-review** loop with a bounded replan
and a bounded reflexion (revision) loop.

```mermaid
graph TD
    START([start]) --> startup["startup<br/>perceive the request<br/>→ structured TravelState"]
    startup --> planner["planner<br/>split goal into 2–3 tasks"]
    planner --> research["research_agent<br/>web search"]
    research --> conditions["conditions_agent<br/>weather"]
    conditions --> budget["budget_agent<br/>budget feasibility"]

    budget -->|"a task failed / never ran<br/>(once)"| replan["replan"]
    replan --> planner
    budget -->|all good| draft

    draft["draft<br/>write the itinerary"] --> evaluate["reflexion_evaluate<br/>a different model scores it 1–5"]
    evaluate -->|"score < 4 and attempts left"| draft
    evaluate -->|"score ≥ 4 or out of attempts"| finalize["finalize"]
    finalize --> shutdown["shutdown"] --> END([end])
```

**The nodes:**

- **startup** — runs *perception*: an LLM extracts a structured `TravelState`
  (destination, dates, budget, interests, pace, …) from the free-text goal.
- **planner** — decomposes the goal into 2–3 ordered tasks, each assigned to one
  specialist executor.
- **research / conditions / budget executors** — ReAct agents, each with access to
  the three tools, that carry out their assigned task.
- **check_results** (edge) — if an executor failed or was skipped, replan once;
  otherwise proceed to drafting.
- **draft** — synthesizes all findings into a day-by-day itinerary.
- **reflexion_evaluate** — a *different* model (the "reviewer") scores the draft
  1–5 and gives a critique. Below the pass score (4), it loops back to `draft` with
  the critique, up to 3 total attempts.
- **finalize** — emits the itinerary, adding an honesty note if it never passed.

**The tools** (all return strings with machine-readable failure prefixes so the
agents never fabricate when a lookup fails):

| Tool | Source | Needs a key? |
|------|--------|-------------|
| `search_travel_info` | DuckDuckGo (`ddgs`) | No |
| `get_destination_weather` | Open-Meteo geocode + forecast | No |
| `estimate_trip_budget` | Pure arithmetic | No |

**Two models, on purpose:** the planning/executing/drafting model
(`openai/gpt-oss-120b` on Groq) is deliberately *different* from the reviewer model
(`qwen/qwen3.8-27b`), so the reviewer isn't grading its own habits.

---

## What happens on one request (sequence)

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant FE as Next.js (Vercel)
    participant API as FastAPI (Render)
    participant G as LangGraph agent
    participant LLM as Groq
    participant DB as Supabase

    U->>FE: Fill form / send chat message
    FE->>API: POST /api/plan  (goal, thread_id, session_id)
    activate API
    API->>G: astream(goal) with thread checkpoint
    loop each graph node
        G->>LLM: perceive / plan / execute / draft / review
        LLM-->>G: result
        G-->>API: node update
        API-->>FE: SSE "progress" event
        FE-->>U: update the progress trail
    end
    G->>DB: persist checkpoint (thread memory)
    API->>DB: save trip (best-effort)
    API-->>FE: SSE "result" event (itinerary + perceived destination)
    deactivate API
    FE->>API: GET /api/images?destination=…
    API-->>FE: normalized image list
    FE-->>U: render itinerary + photo gallery
```

---

## Observability with LangSmith

A multi-agent pipeline that makes many sequential LLM calls is hard to debug
blind — when a plan is slow, wrong, or loops, you need to see *which* node and
*which* model call caused it. AtlasPilot has first-class
[LangSmith](https://smith.langchain.com) tracing built in for exactly this.

Because the agent is built on LangChain/LangGraph, every node, tool call, and
model call is **auto-instrumented** — you don't annotate anything in the code.
When tracing is on, each `/api/plan` run becomes a single trace in LangSmith, with
nested spans for perception → planner → each executor (and its tool calls) →
draft → reflexion review, each showing its inputs, outputs, latency, and token
usage.

```mermaid
graph TD
    subgraph Render["FastAPI backend (Render)"]
        LS["startup: apply_langsmith_env()<br/>sets LANGSMITH_* env vars"]
        AG["LangGraph agent run"]
        N1["startup / perception"]
        N2["planner"]
        N3["research · conditions · budget<br/>(tool calls)"]
        N4["draft"]
        N5["reflexion_evaluate"]
        AG --> N1 --> N2 --> N3 --> N4 --> N5
    end

    LLM["Groq LLM calls"]
    N2 --> LLM
    N3 --> LLM
    N4 --> LLM
    N5 --> LLM

    LS -. "enables tracing when<br/>LANGSMITH_TRACING=true<br/>+ API key present" .-> AG

    subgraph LangSmith["LangSmith (smith.langchain.com)"]
        TR["Project: ATLAS-Travel-Planning-Project<br/>one trace per run<br/>nested spans per node + LLM call<br/>inputs · outputs · latency · tokens"]
    end

    AG -. "auto-instrumented<br/>spans exported" .-> TR
    LLM -. "prompt / completion<br/>token usage" .-> TR
```

### How it's wired

LangChain reads its tracing configuration from environment variables. The catch:
`pydantic-settings` loads values into a typed `Settings` object, not back into
`os.environ` where LangChain looks. So on startup the app copies the configured
values into the process environment:

```python
# app/config.py — called once from the FastAPI lifespan on startup
def apply_langsmith_env(self) -> bool:
    if not (self.langsmith_tracing and self.langsmith_api_key):
        return False            # off unless BOTH the flag and a key are set
    os.environ["LANGSMITH_TRACING"]  = "true"
    os.environ["LANGCHAIN_TRACING_V2"] = "true"   # compat with older flag name
    os.environ["LANGSMITH_API_KEY"]  = self.langsmith_api_key
    os.environ["LANGSMITH_PROJECT"]  = self.langsmith_project
    os.environ["LANGSMITH_ENDPOINT"] = self.langsmith_endpoint
    # ... LANGCHAIN_* aliases set too
    return True
```

Tracing is **opt-in and safe by default**: it only turns on when *both*
`LANGSMITH_TRACING=true` and a `LANGSMITH_API_KEY` are present. When it enables,
the backend logs `LangSmith tracing enabled (project=...)` at startup. It has no
effect on the agent's behavior or responses — purely observability.

### Enabling it

Get a key from [smith.langchain.com](https://smith.langchain.com) (Settings → API
Keys), then set these env vars — in `backend/.env` locally, or in the Render
dashboard for production:

| Variable | Value |
|----------|-------|
| `LANGSMITH_TRACING` | `true` |
| `LANGSMITH_API_KEY` | your LangSmith key (`lsv2_...`) |
| `LANGSMITH_PROJECT` | `ATLAS-Travel-Planning-Project` (or any name) |

Run a plan, then open your project in LangSmith — each run appears as a trace you
can expand node by node.

### What the traces are good for

- **Latency** — see exactly which node/model call dominates a slow plan (the
  reflexion revision loop and sequential executors are the usual suspects).
- **Token usage & cost** — per-call token counts across the whole run.
- **Debugging quality** — inspect the planner's task breakdown, each executor's
  tool inputs/outputs, and the reviewer's score and critique for a given draft.
- **Failures** — a tool returning a failure prefix or an LLM error shows up on the
  exact span that produced it.

---

## Tech stack

**Frontend**
- Next.js 15 (App Router) + React 19
- Tailwind CSS v4, shadcn/ui-style components
- Server-Sent Events consumed via a streaming `fetch` reader
- `react-markdown` + `rehype-raw` for itinerary rendering
- Vitest + Testing Library

**Backend**
- FastAPI + Uvicorn
- LangGraph + LangChain (`create_react_agent` executors, `StateGraph`)
- `langchain-groq` (Groq-hosted models)
- `langgraph-checkpoint-postgres` (`AsyncPostgresSaver`) on Supabase
- `psycopg` (async) connection pool
- Pydantic v2 / pydantic-settings
- pytest

**Infra & observability**
- Vercel (frontend), Render (backend, Docker), Supabase (Postgres)
- LangSmith tracing (optional, auto-instrumented) — see
  [Observability with LangSmith](#observability-with-langsmith)

---

## Project structure

```
AtlasPilot/
├── backend/                 FastAPI + LangGraph agent (deployed to Render)
│   ├── app/
│   │   ├── main.py          app factory, CORS, lifespan (DB + LangSmith)
│   │   ├── config.py        env-driven settings
│   │   ├── agent/
│   │   │   ├── schemas.py    TravelState, Task, Plan, TaskResult, AppState
│   │   │   ├── llm.py        Groq model factory (agent + reviewer)
│   │   │   ├── tools.py      search / weather / budget tools
│   │   │   ├── graph.py      perception, nodes, routers, build_app, run_system
│   │   │   └── cli.py        local CLI runner
│   │   ├── api/             plan (SSE), images, trips routers
│   │   ├── images/          Unsplash / Pexels / Wikimedia providers
│   │   └── db/              Postgres pool, checkpointer, trips repo
│   ├── tests/              pytest suite
│   └── Dockerfile
├── frontend/                Next.js app (deployed to Vercel)
│   └── src/
│       ├── app/            layout, page, error/not-found
│       ├── components/     Planner, SeedForm, ProgressTrail, Itinerary,
│       │                   ChatPanel, DestinationGallery, Header, Hero, ui/*
│       └── lib/            typed API client + SSE reader, session helper
├── docs/                    ARCHITECTURE, DEPLOYMENT, PHASE1_BACKLOG
├── notebooks/               original research notebooks (reference only)
└── render.yaml              Render blueprint for the backend
```

---

## Run it locally

You need **Python 3.12**, **Node.js 18+**, and a **Groq API key**
(free at [console.groq.com](https://console.groq.com)). A Supabase URL is optional
locally — without it the agent still runs with in-memory session memory.

### 1. Backend

```bash
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env               # then set GROQ_API_KEY (SUPABASE_DB_URL optional)
uvicorn app.main:app --reload --port 8000
```

Check: open http://localhost:8000/health → `{"status":"ok"}` and
http://localhost:8000/docs for the API.

Run the agent straight from the CLI (no frontend needed):

```bash
python -m app.agent.cli "Plan a 5-day relaxed trip to Paris, $2500, museums and cafes"
```

### 2. Frontend

```bash
cd frontend
npm install
copy .env.local.example .env.local   # set NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

Open http://localhost:3000.

---

## Environment variables

**Backend** (`backend/.env`):

| Variable | Required | Description |
|----------|----------|-------------|
| `GROQ_API_KEY` | ✅ | Groq key for all LLM calls |
| `SUPABASE_DB_URL` | optional | Postgres URL (use Supabase **session pooler**, port 5432). Without it, memory is in-process. |
| `ALLOWED_ORIGINS` | ✅ (prod) | Comma-separated frontend origins, **no trailing slash** |
| `IMAGE_PROVIDER` | optional | `wikimedia` (default) / `unsplash` / `pexels` |
| `UNSPLASH_ACCESS_KEY` / `PEXELS_API_KEY` | optional | only if using that provider |
| `AGENT_MODEL` / `EVALUATOR_MODEL` | optional | override the default Groq models |
| `LANGSMITH_TRACING` + `LANGSMITH_API_KEY` | optional | enable LangSmith tracing |

**Frontend** (`frontend/.env.local`):

| Variable | Description |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | Base URL of the backend (e.g. the Render URL in production) |

Full deployment walkthrough: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## Deployment

- **Supabase** → create a project, copy the **session pooler** connection URI.
- **Render** → deploy `/backend` as a Docker web service; set the env vars above
  (set `ALLOWED_ORIGINS` to your Vercel URL, no trailing slash).
- **Vercel** → import the repo with **root directory `frontend`**; set
  `NEXT_PUBLIC_API_URL` to the Render URL.

Step-by-step with screenshots-worth-of-detail: [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

---

## Testing

```bash
# backend
cd backend && .venv\Scripts\python.exe -m pytest -q

# frontend
cd frontend && npm run test
```

The backend suite covers the schemas, tools (budget math + mocked network for
search/weather), the graph routers, the SSE endpoint, image provider
normalization/fallback, and error handling. Tests marked `live` (which call Groq)
are skipped unless a key is present.

---

## Design decisions

- **Two-tier, not all-serverless.** A full agent run streams for tens of seconds
  and makes many sequential LLM calls — a long-lived FastAPI process on Render
  suits that far better than short-lived serverless functions, while Vercel serves
  the polished frontend.
- **SSE over a single slow response.** Progress is streamed node-by-node so the
  user sees the agent working instead of a spinner.
- **Tools fail loudly, not silently.** Every tool returns an explicit failure
  prefix, and prompts tell the agents to surface "not available" rather than
  invent facts.
- **Separate reviewer model.** Reflexion scoring uses a different model from the
  one that wrote the draft, so self-review is less of a rubber stamp.
- **Session pooler for Supabase.** The direct connection is IPv6-only on new
  projects; the session pooler is IPv4-reachable and matches how the async
  checkpointer holds connections.

---

## Roadmap (Phase 1)

Deferred from the research notebooks, planned next:

- More specialist agents (flights, lodging, local events, entry requirements) with
  a dynamic supervisor router.
- Long-term, cross-session memory via Supabase **pgvector**.
- MCP tool server as its own always-on service.
- Image perception (parse a booking screenshot into a `TravelState`).
- Token-level streaming of the itinerary; structured day/activity cards with map pins.
- Retry/back-off and a model-fallback ladder for Groq rate limits.

See [`docs/PHASE1_BACKLOG.md`](docs/PHASE1_BACKLOG.md).
