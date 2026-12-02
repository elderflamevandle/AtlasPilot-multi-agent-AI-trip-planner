# AtlasPilot (MyAtlas AI) — Travel Planning Agent

An AI-powered travel planning assistant. A user describes a trip (via a structured
form or chat), and a multi-agent [LangGraph](https://langchain-ai.github.io/langgraph/)
pipeline researches options, checks the weather, sanity-checks the budget, drafts a
day-by-day itinerary, self-reviews it, and returns the result — alongside a gallery of
destination photos.

This repository is the **Phase 0** productionization of an earlier set of research
notebooks (`/notebooks`). It turns that notebook logic into a deployable two-tier app.

## Architecture

```
┌────────────────────┐        ┌──────────────────────────────┐        ┌──────────────┐
│  Next.js frontend  │  HTTPS │  FastAPI backend (Render)     │  SQL   │  Supabase    │
│  (Vercel)          │  SSE   │  LangGraph agent + image API  │ ─────▶ │  Postgres    │
│  form + chat +     │ ─────▶ │  /api/plan /api/images /trips │        │  checkpoints │
│  image gallery     │        │                               │        │  + trips     │
└────────────────────┘        └──────────────────────────────┘        └──────────────┘
```

- **`/backend`** — Python FastAPI service wrapping the LangGraph agent. Streams
  node-level progress over Server-Sent Events. Hosted on Render.
- **`/frontend`** — Next.js (App Router) + Tailwind + shadcn/ui. Hosted on Vercel.
- **Supabase** — shared Postgres: LangGraph checkpoint tables (per-session memory) and
  a `trips` table for saved sessions.
- **`/notebooks`** — the original research notebooks. **Do not edit**; kept for reference.

## Quick start (local)

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
cp .env.example .env            # then fill in GROQ_API_KEY etc.
uvicorn app.main:app --reload --port 8000
```

Visit http://localhost:8000/health → `{"status":"ok"}`.

### Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # set NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev
```

Visit http://localhost:3000.

## Environment variables

See `backend/.env.example` and `frontend/.env.local.example` for the full list.
Deployment details are in [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Phase 1 backlog

Features present in the notebooks but intentionally deferred: MCP tool server as a
separate service, pgvector long-term/cross-session memory, image perception
(booking-screenshot parsing), the supervisor graph variant, and the offline
LLM-as-judge eval harness. See [`docs/PHASE1_BACKLOG.md`](docs/PHASE1_BACKLOG.md).
