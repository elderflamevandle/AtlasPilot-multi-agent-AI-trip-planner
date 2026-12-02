# Deployment Guide

AtlasPilot is two deployables plus a shared database:

| Piece    | Hosts on | Why |
|----------|----------|-----|
| Frontend | Vercel   | Next.js native host, custom domain, CDN |
| Backend  | Render   | long-lived Python process (the agent streams for 20–60s; serverless would time out) |
| Database | Supabase | managed Postgres; stores LangGraph checkpoints + saved trips |

Deploy in this order: **Supabase → Render → Vercel**.

---

## 1. Supabase (database)

1. Create a project at [supabase.com](https://supabase.com).
2. Get the connection string: **Project Settings → Database → Connection string → URI**.
   - For the Render service (long-lived), use the **direct** connection on port `5432`:
     `postgresql://postgres:[PASSWORD]@db.[REF].supabase.co:5432/postgres`
   - If you later run on a serverless host, use the **pooler** on port `6543` with
     `?sslmode=require`.
3. (Optional) Run `backend/app/db/migrations.sql` in the Supabase **SQL Editor**.
   The backend also creates the `trips` table automatically on startup, and the
   LangGraph checkpoint tables are created by `AsyncPostgresSaver.setup()` on first
   boot — so this step is optional but good for an explicit, reviewed schema.

No pgvector or extensions are required for Phase 0.

---

## 2. Render (backend)

Option A — **Blueprint** (recommended): the repo ships `render.yaml`. In Render,
**New → Blueprint**, pick this repo; it provisions a Docker web service from
`/backend`.

Option B — **Manual**: New → Web Service → connect repo → root directory `backend`
→ runtime Docker (uses `backend/Dockerfile`).

Set these environment variables (dashboard → Environment):

| Variable | Value |
|----------|-------|
| `GROQ_API_KEY` | your Groq key (required) |
| `SUPABASE_DB_URL` | the Supabase URI from step 1 |
| `ALLOWED_ORIGINS` | your Vercel URL(s), comma-separated, e.g. `https://atlaspilot.vercel.app,https://yourdomain.com` |
| `IMAGE_PROVIDER` | `wikimedia` (no key) or `unsplash` / `pexels` |
| `UNSPLASH_ACCESS_KEY` | if using Unsplash |
| `PEXELS_API_KEY` | if using Pexels |
| `AGENT_MODEL` | `openai/gpt-oss-120b` (default) |
| `EVALUATOR_MODEL` | `qwen/qwen3.8-27b` (default) |

Health check path: `/health`. After deploy, confirm:

```
curl https://YOUR-RENDER-URL.onrender.com/health   # {"status":"ok"}
curl "https://YOUR-RENDER-URL.onrender.com/api/images?destination=Paris&count=3"
```

> **Checkpointer setup** runs automatically on first boot (`AsyncPostgresSaver.setup()`
> is idempotent). No manual migration command is needed. If the DB is unreachable at
> boot, the backend degrades to in-memory memory and logs a warning — the agent still
> runs, but `/api/trips` returns 503 and memory won't survive restarts.

> **Free tier note:** Render's free web service sleeps after inactivity and cold-starts
> (~30s). Use the `starter` plan to keep it warm for a real demo.

---

## 3. Vercel (frontend)

1. **New Project** → import this repo → set **Root Directory** to `frontend`.
2. Framework preset: **Next.js** (auto-detected).
3. Environment variable:

   | Variable | Value |
   |----------|-------|
   | `NEXT_PUBLIC_API_URL` | your Render URL, e.g. `https://atlaspilot-api.onrender.com` |

4. Deploy. Add your custom domain under **Settings → Domains**.
5. Go back to Render and make sure `ALLOWED_ORIGINS` includes the exact Vercel and
   custom-domain origins (scheme + host, no trailing slash).

---

## 4. Post-deploy smoke checklist

On the production domain:

- [ ] `GET /health` on the backend returns `{"status":"ok"}`.
- [ ] The landing page loads with the hero and form.
- [ ] Submitting the form streams progress steps ("Researching…", "Checking the
      weather…", "Drafting…") and then renders an itinerary.
- [ ] The destination image gallery loads with photos + credits.
- [ ] A follow-up chat message refines the itinerary (same thread).
- [ ] Refreshing the page and planning again: the trip is saved (check the Supabase
      `trips` table).
- [ ] CORS: no browser console errors about blocked origins.

---

## Local development

See the root `README.md`. In short: backend `uvicorn app.main:app --reload`,
frontend `npm run dev`, with `NEXT_PUBLIC_API_URL=http://localhost:8000`.
