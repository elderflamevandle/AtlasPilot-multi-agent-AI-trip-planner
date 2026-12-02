"""The AtlasPilot LangGraph agent.

Ported from notebooks p4 (multi-agent planner/executor graph) and p5 (Reflexion
loop + run entry point). Phase 0 simplifications vs the notebooks:

* tools are the plain LangChain tools in ``tools.ATLAS_TOOLS`` (no MCP server);
* image perception is dropped;
* the graph is compiled with a checkpointer only (per-thread memory), matching
  the notebook's final ``build_app``. The checkpointer is injected by the caller
  (``InMemorySaver`` in tests/CLI; ``AsyncPostgresSaver`` in the API, Task 7).

Graph shape:

    START -> startup -> planner
          -> research_agent -> conditions_agent -> budget_agent
          -> [check_results] -> (replan -> planner)  OR  draft
    draft -> reflexion_evaluate -> [reflexion_router] -> (revise -> draft) OR finalize
    finalize -> shutdown -> END
"""

from __future__ import annotations

import json
import re
from functools import partial
from typing import Any, Optional

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

try:  # langchain 1.x
    from langchain.agents import create_agent as _create_agent  # type: ignore
except Exception:  # langchain 0.3.x / langgraph
    from langgraph.prebuilt import create_react_agent as _create_agent

from app.agent.llm import get_agent_llm, get_evaluator_llm
from app.agent.schemas import AppState, Plan, Task, TaskResult, TravelState
from app.agent.tools import ATLAS_TOOLS

# ---- Reflexion constants (from notebook p5) ---------------------------------

REFLEXION_MAX_ATTEMPTS = 3  # 1 initial draft + up to 2 revisions
REFLEXION_PASS_SCORE = 4  # on a 1-5 scale

# Tool failure prefixes an executor output may contain.
_FAILURE_PREFIXES = (
    "SEARCH_TOOL_FAILURE",
    "SEARCH_INPUT_ERROR",
    "BUDGET_INPUT_ERROR",
    "WEATHER_TOOL_FAILURE",
    "WEATHER_INPUT_ERROR",
    "AMBIGUOUS_LOCATION",
    "LOCATION_NOT_FOUND",
)

# Friendly labels surfaced to the UI as each node runs (Task 5 uses these).
NODE_PROGRESS_LABELS = {
    "startup": "Understanding your request…",
    "planner": "Planning the trip…",
    "research_agent": "Researching options…",
    "conditions_agent": "Checking the weather…",
    "budget_agent": "Checking the budget…",
    "replan": "Adjusting the plan…",
    "draft": "Drafting your itinerary…",
    "reflexion_evaluate": "Reviewing the draft…",
    "finalize": "Finalizing…",
    "shutdown": "Done.",
}


# ---- Helpers ----------------------------------------------------------------


def strip_think(text: str) -> str:
    """Remove ``<think>...</think>`` blocks some models emit."""
    if not text:
        return ""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def parse_json_block(text: str) -> dict[str, Any]:
    """Pull the first JSON object out of an LLM response, tolerant of fences."""
    if not text:
        return {}
    cleaned = strip_think(text)
    # Strip markdown code fences if present.
    cleaned = re.sub(r"^```(?:json)?|```$", "", cleaned.strip(), flags=re.MULTILINE)
    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


def _message_text(result: Any) -> str:
    """Extract assistant text from a create_react_agent invoke result."""
    if isinstance(result, dict) and "messages" in result:
        msgs = result["messages"]
        if msgs:
            last = msgs[-1]
            return strip_think(getattr(last, "content", str(last)))
    return strip_think(str(result))


def _detect_failure(output: str) -> Optional[str]:
    for prefix in _FAILURE_PREFIXES:
        if prefix in output:
            return prefix
    return None


# ---- Perception -------------------------------------------------------------


def clean_text_input(raw_text: str) -> str:
    if not isinstance(raw_text, str):
        return raw_text
    return " ".join(raw_text.strip().split())


def perceive_text(raw_text: str) -> TravelState:
    """Extract a structured ``TravelState`` from the user's free-text request."""
    cleaned = clean_text_input(raw_text)
    structured = get_agent_llm().with_structured_output(TravelState)
    prompt = f"""You are extracting travel information from a user's request.
Extract the information into the TravelState schema.

Rules:
1. Only extract information explicitly stated or clearly implied.
2. Do not invent missing values; leave them at their defaults.
3. Use unclear_fields only when information is genuinely ambiguous or
   conflicting — not merely because the user did not mention it.

User travel request:
{cleaned}
"""
    try:
        return structured.invoke(prompt)
    except Exception:
        # Perception must never hard-fail the graph; fall back to a bare state.
        return TravelState()


# ---- Executor construction --------------------------------------------------

_EXECUTOR_PROMPTS = {
    "research_agent": (
        "You are the research specialist for a travel planner. Use the search "
        "tool to find current, concrete options (attractions, neighborhoods, "
        "restaurants, events). If a tool returns a string beginning with an "
        "uppercase FAILURE/ERROR/AMBIGUOUS/NOT_FOUND prefix, do not invent an "
        "answer — report that the information could not be retrieved."
    ),
    "conditions_agent": (
        "You are the conditions specialist. Use the weather tool to report the "
        "climate/forecast for the destination and dates. If the tool returns an "
        "uppercase failure/ambiguity prefix, surface that honestly instead of "
        "guessing."
    ),
    "budget_agent": (
        "You are the budget specialist. Use the budget tool to judge whether the "
        "trip is financially realistic and summarize the per-day discretionary "
        "amount. If inputs are missing, state reasonable assumptions explicitly."
    ),
}


def _build_executors() -> dict[str, Any]:
    llm = get_agent_llm()
    executors: dict[str, Any] = {}
    for name, prompt in _EXECUTOR_PROMPTS.items():
        try:
            executors[name] = _create_agent(llm, ATLAS_TOOLS, prompt=prompt)
        except TypeError:
            # Older signature: prompt passed as state_modifier / no prompt kw.
            executors[name] = _create_agent(llm, ATLAS_TOOLS)
    return executors


def _task_for(state: AppState, agent_name: str) -> Optional[Task]:
    if not state.plan:
        return None
    for task in state.plan.tasks:
        if task.assigned_agent == agent_name:
            return task
    return None


def _context(state: AppState) -> str:
    p = state.perception
    parts = [f"Trip goal: {state.goal}"]
    if p:
        parts.append(f"Perceived details: {p.model_dump()}")
    for tr in state.completed_tasks:
        parts.append(f"[{tr.agent} result] {tr.output}")
    return "\n".join(parts)


# ---- Nodes ------------------------------------------------------------------


def startup_node(state: AppState) -> dict[str, Any]:
    perception = perceive_text(state.goal)
    return {"perception": perception}


def planner_node(state: AppState, agent=None) -> dict[str, Any]:
    llm = agent or get_agent_llm()
    planner = llm.with_structured_output(Plan)
    ctx = _context(state)
    prompt = f"""You are the planner for a travel-planning multi-agent system.
Decompose the goal into 2-3 ordered tasks. Assign each task to exactly one of:
- research_agent (finds attractions / options via web search)
- conditions_agent (checks weather / climate)
- budget_agent (checks budget feasibility)

Return a Plan. Keep tasks concrete and non-overlapping.

{ctx}
"""
    try:
        plan = planner.invoke(prompt)
    except Exception:
        # Fallback deterministic plan so the graph always proceeds.
        plan = Plan(
            reasoning="fallback default plan",
            tasks=[
                Task(step=1, description="Research attractions and options",
                     assigned_agent="research_agent"),
                Task(step=2, description="Check weather for the dates",
                     assigned_agent="conditions_agent"),
                Task(step=3, description="Check budget feasibility",
                     assigned_agent="budget_agent"),
            ],
        )
    return {"plan": plan}


def _run_executor(state: AppState, agent_name: str, executors: dict[str, Any]) -> dict[str, Any]:
    task = _task_for(state, agent_name)
    if task is None:
        return {}  # this agent was not assigned a task in the plan
    executor = executors[agent_name]
    message = (
        f"{_context(state)}\n\nYour assigned task (step {task.step}): "
        f"{task.description}"
    )
    try:
        result = executor.invoke({"messages": [HumanMessage(content=message)]})
        output = _message_text(result)
    except Exception as exc:
        output = f"EXECUTOR_FAILURE: {exc}"
    failure = _detect_failure(output) or (
        "EXECUTOR_FAILURE" if output.startswith("EXECUTOR_FAILURE") else None
    )
    tr = TaskResult(
        agent=agent_name,
        step=task.step,
        output=output,
        success=failure is None,
        note=failure,
    )
    return {"completed_tasks": [tr]}


def replan_node(state: AppState) -> dict[str, Any]:
    return {"replan_count": state.replan_count + 1, "needs_replan": False}


def make_draft_node(extra_rules: str = ""):
    def draft_node(state: AppState) -> dict[str, Any]:
        llm = get_agent_llm()
        ctx = _context(state)
        critique = ""
        if state.critique:
            critique = (
                f"\n\nA reviewer critiqued the previous draft. Address it:\n"
                f"{state.critique}"
            )
        prompt = f"""You are the writer for a travel planner. Using the research,
weather and budget findings below, write a clear, realistic day-by-day itinerary
for the user. Be specific and practical. Do not invent facts that the findings
contradict or mark as unavailable.

FORMATTING RULES (important — the output is rendered as Markdown):
- Write each day as a section with a `## Day N — <title>` heading, then a short
  intro sentence, then a bulleted list of the day's activities. Prefer bullet
  lists over tables for the day-by-day schedule.
- Each bullet should read like `- **9:00 AM** — Visit the Louvre (~$17).`
- Use a Markdown table ONLY for the budget summary or a compact overview, with
  short cells. NEVER put bullet points or multiple lines inside a single table
  cell, and NEVER use `<br>`, `<br/>`, or any raw HTML tags anywhere.
- Use `**bold**` for place names and times, blank lines between sections, and a
  `---` divider between days. Keep paragraphs short.
{extra_rules}

{ctx}{critique}
"""
        try:
            resp = llm.invoke(prompt)
            draft = strip_think(getattr(resp, "content", str(resp)))
        except Exception as exc:
            draft = f"Could not generate an itinerary due to an error: {exc}"
        return {"draft": draft}

    return draft_node


def reflexion_evaluate_node(state: AppState) -> dict[str, Any]:
    evaluator = get_evaluator_llm()
    prompt = f"""You are a strict reviewer scoring a travel itinerary draft from 1
to 5 (5 = excellent, realistic, addresses the user's goal and constraints).
Return ONLY a JSON object: {{"score": <int 1-5>, "critique": "<short critique>"}}.

User goal: {state.goal}

Draft:
{state.draft}
"""
    try:
        resp = evaluator.invoke(prompt)
        parsed = parse_json_block(getattr(resp, "content", str(resp)))
        score = int(parsed.get("score", 0))
        critique = str(parsed.get("critique", "")).strip()
    except Exception:
        score, critique = 0, ""
    score = max(0, min(score, 5))
    attempts = state.reflexion_attempts + 1
    return {
        "reflexion_score": score,
        "critique": critique,
        "reflexion_attempts": attempts,
        "reflexion_history": [{"attempt": attempts, "score": score, "critique": critique}],
    }


def finalize_node(state: AppState) -> dict[str, Any]:
    output = state.draft or "No itinerary could be produced."
    notes: list[str] = []
    if state.reflexion_score < REFLEXION_PASS_SCORE:
        notes.append(
            "Note: I could not fully satisfy every constraint within the review "
            "budget; treat the finer details as suggestions to confirm."
        )
    return {"final_output": output, "user_notes": notes}


def shutdown_node(state: AppState) -> dict[str, Any]:
    return {}


# ---- Routers ----------------------------------------------------------------


def check_results(state: AppState) -> str:
    """Decide whether to replan (a task failed / never ran) or move to drafting."""
    if not state.plan:
        return "draft"
    assigned = {t.assigned_agent for t in state.plan.tasks}
    ran = {tr.agent for tr in state.completed_tasks}
    any_failed = any(not tr.success for tr in state.completed_tasks)
    missing = assigned - ran
    if (missing or any_failed) and state.replan_count < 1:
        return "replan"
    return "draft"


def reflexion_router(state: AppState) -> str:
    if (
        state.reflexion_score >= REFLEXION_PASS_SCORE
        or state.reflexion_attempts >= REFLEXION_MAX_ATTEMPTS
    ):
        return "accept"
    return "revise"


# ---- Graph builder ----------------------------------------------------------


def build_app(checkpointer=None, draft_extra_rules: str = ""):
    """Compile the agent graph. Pass a checkpointer for per-thread memory."""
    executors = _build_executors()
    g = StateGraph(AppState)

    g.add_node("startup", startup_node)
    g.add_node("planner", partial(planner_node, agent=get_agent_llm()))
    g.add_node("research_agent", partial(_run_executor, agent_name="research_agent", executors=executors))
    g.add_node("conditions_agent", partial(_run_executor, agent_name="conditions_agent", executors=executors))
    g.add_node("budget_agent", partial(_run_executor, agent_name="budget_agent", executors=executors))
    g.add_node("replan", replan_node)
    g.add_node("draft", make_draft_node(draft_extra_rules))
    g.add_node("reflexion_evaluate", reflexion_evaluate_node)
    g.add_node("finalize", finalize_node)
    g.add_node("shutdown", shutdown_node)

    g.add_edge(START, "startup")
    g.add_edge("startup", "planner")
    g.add_edge("planner", "research_agent")
    g.add_edge("research_agent", "conditions_agent")
    g.add_edge("conditions_agent", "budget_agent")
    g.add_conditional_edges("budget_agent", check_results, {"replan": "replan", "draft": "draft"})
    g.add_edge("replan", "planner")
    g.add_edge("draft", "reflexion_evaluate")
    g.add_conditional_edges("reflexion_evaluate", reflexion_router, {"revise": "draft", "accept": "finalize"})
    g.add_edge("finalize", "shutdown")
    g.add_edge("shutdown", END)

    return g.compile(checkpointer=checkpointer or InMemorySaver())


def extract_output(final_state: dict[str, Any]) -> str:
    """Pull the user-facing itinerary text from the final graph state."""
    out = final_state.get("final_output") or final_state.get("draft") or ""
    notes = final_state.get("user_notes") or []
    if notes:
        out = out + "\n\n" + "\n".join(notes)
    return out.strip()


_default_app = None


def get_default_app():
    global _default_app
    if _default_app is None:
        _default_app = build_app()
    return _default_app


def set_default_app(app) -> None:
    """Override the shared graph (e.g. to use the Postgres checkpointer)."""
    global _default_app
    _default_app = app


async def run_system(
    goal: str, thread_id: str = "default", app_graph=None
) -> dict[str, Any]:
    """Run the agent end to end.

    Returns a dict with the final itinerary ``text`` and the perceived
    ``TravelState`` (the frontend needs ``destination`` for the image gallery).
    """
    graph = app_graph or get_default_app()
    config = {"configurable": {"thread_id": thread_id}}
    final = await graph.ainvoke({"goal": goal}, config)
    perception = final.get("perception")
    return {
        "text": extract_output(final),
        "perception": perception.model_dump() if isinstance(perception, TravelState) else None,
        "reflexion_score": final.get("reflexion_score", 0),
    }
