"""Unit tests for graph routers and helpers (no LLM calls)."""

from __future__ import annotations

import os

import pytest

from app.agent import graph
from app.agent.schemas import AppState, Plan, Task, TaskResult


def _state_with_plan(**kwargs) -> AppState:
    plan = Plan(
        reasoning="r",
        tasks=[
            Task(step=1, description="research", assigned_agent="research_agent"),
            Task(step=2, description="weather", assigned_agent="conditions_agent"),
            Task(step=3, description="budget", assigned_agent="budget_agent"),
        ],
    )
    return AppState(goal="trip", plan=plan, **kwargs)


# ---- check_results ----------------------------------------------------------


def test_check_results_all_ran_ok_goes_draft() -> None:
    state = _state_with_plan(
        completed_tasks=[
            TaskResult(agent="research_agent", step=1, output="ok"),
            TaskResult(agent="conditions_agent", step=2, output="ok"),
            TaskResult(agent="budget_agent", step=3, output="ok"),
        ]
    )
    assert graph.check_results(state) == "draft"


def test_check_results_missing_task_triggers_replan() -> None:
    state = _state_with_plan(
        completed_tasks=[TaskResult(agent="research_agent", step=1, output="ok")]
    )
    assert graph.check_results(state) == "replan"


def test_check_results_failed_task_triggers_replan() -> None:
    state = _state_with_plan(
        completed_tasks=[
            TaskResult(agent="research_agent", step=1, output="SEARCH_TOOL_FAILURE",
                       success=False, note="SEARCH_TOOL_FAILURE"),
            TaskResult(agent="conditions_agent", step=2, output="ok"),
            TaskResult(agent="budget_agent", step=3, output="ok"),
        ]
    )
    assert graph.check_results(state) == "replan"


def test_check_results_replan_capped_at_one() -> None:
    state = _state_with_plan(
        replan_count=1,
        completed_tasks=[TaskResult(agent="research_agent", step=1, output="ok")],
    )
    # already replanned once -> proceed to draft even though tasks are missing
    assert graph.check_results(state) == "draft"


def test_check_results_no_plan_goes_draft() -> None:
    assert graph.check_results(AppState(goal="trip")) == "draft"


# ---- reflexion_router -------------------------------------------------------


def test_reflexion_accept_on_pass_score() -> None:
    state = AppState(goal="t", reflexion_score=graph.REFLEXION_PASS_SCORE,
                     reflexion_attempts=1)
    assert graph.reflexion_router(state) == "accept"


def test_reflexion_revise_below_score() -> None:
    state = AppState(goal="t", reflexion_score=2, reflexion_attempts=1)
    assert graph.reflexion_router(state) == "revise"


def test_reflexion_accept_when_attempts_exhausted() -> None:
    state = AppState(goal="t", reflexion_score=1,
                     reflexion_attempts=graph.REFLEXION_MAX_ATTEMPTS)
    assert graph.reflexion_router(state) == "accept"


# ---- helpers ----------------------------------------------------------------


def test_strip_think() -> None:
    assert graph.strip_think("<think>secret</think>hello") == "hello"


def test_parse_json_block_plain() -> None:
    assert graph.parse_json_block('{"score": 4, "critique": "good"}') == {
        "score": 4,
        "critique": "good",
    }


def test_parse_json_block_fenced_with_think() -> None:
    text = '<think>reasoning</think>```json\n{"score": 5, "critique": "x"}\n```'
    assert graph.parse_json_block(text) == {"score": 5, "critique": "x"}


def test_parse_json_block_garbage() -> None:
    assert graph.parse_json_block("no json here") == {}


def test_detect_failure() -> None:
    assert graph._detect_failure("AMBIGUOUS_LOCATION: ...") == "AMBIGUOUS_LOCATION"
    assert graph._detect_failure("all good") is None


def test_extract_output_with_notes() -> None:
    out = graph.extract_output({"final_output": "Day 1...", "user_notes": ["caveat"]})
    assert "Day 1..." in out and "caveat" in out


# ---- live end-to-end (opt-in) ----------------------------------------------


@pytest.mark.live
@pytest.mark.skipif(not os.getenv("GROQ_API_KEY"), reason="needs GROQ_API_KEY")
def test_run_system_live() -> None:
    import asyncio

    result = asyncio.run(
        graph.run_system(
            "Plan a 3-day relaxed trip to Paris, $2000, museums and cafes",
            thread_id="pytest-live",
        )
    )
    assert isinstance(result["text"], str) and len(result["text"]) > 50
