# Phase 1 Backlog

Phase 0 shipped the essential agent as a deployable website. These capabilities
exist in the research notebooks (`/notebooks`) or are natural next steps; they
were intentionally deferred to keep the first deploy small and reliable.

## From the notebooks (present, deferred)

- **MCP tool server as a separate service.** p2/p3 wrap the three tools in a
  `FastMCP` streamable-http server and consume them via `langchain-mcp-adapters`.
  Phase 0 calls the tools directly (behaviorally identical). To revive MCP, run the
  server as its own Render service and point the executors at its URL — do not run
  it as an in-process daemon thread (that was Colab-only and won't survive a
  restart cleanly).
- **Long-term / cross-session memory (pgvector).** p3 uses a `PostgresStore` with
  `BAAI/bge-large-en-v1.5` embeddings and memory tools (`save_memory`, `get_memory`,
  `search_memories`) namespaced `("atlas", user_id, category)`. Supabase supports
  `pgvector` natively — enable the extension and attach the store to the compiled
  graph (`build_app(..., store=...)`). Requires real user identity (see Auth).
- **Image perception.** p1 has `perceive_booking_image` (parse a flight/hotel
  screenshot into `TravelState`). Re-add as an upload endpoint + a vision-capable
  model; the current agent model is text-only.
- **Supervisor graph variant.** p4 has an alternative `add_conditional_edges`
  supervisor that routes one hop at a time (`MAX_HOPS=4`) instead of the fixed
  planner→executors spine. Useful when adding more specialist agents.
- **Offline LLM-as-judge eval harness.** p5 §18 has a `judge_prompt` / `run_eval`
  over a `TEST_SET`. Port into a `scripts/eval` job for regression tracking.

## Product next steps

- **User accounts.** Replace the anonymous `localStorage` session id with real auth
  (Supabase Auth fits). Unlocks per-user long-term memory and trip history across
  devices.
- **"Multiple agents" expansion** (your stated goal): add specialist executors
  (flights, lodging, local-events, visa/entry-requirements) and switch the planner
  to the supervisor pattern so it can route dynamically among them.
- **Streaming token output.** Currently the itinerary arrives as one block after the
  node completes. Stream `draft` tokens for a live-typing effect.
- **Richer itinerary UI.** Parse the draft into structured day/activity cards with
  map pins instead of rendering raw markdown.
- **Rate-limit resilience.** The notebooks noted Groq free-tier token caps. Add
  retry-with-backoff and a model-fallback ladder.
