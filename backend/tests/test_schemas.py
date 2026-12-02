"""Tests for the agent Pydantic schemas."""

from __future__ import annotations

from app.agent.schemas import AppState, Plan, Task, TaskResult, TravelState


def test_travelstate_defaults() -> None:
    s = TravelState()
    assert s.destination is None
    assert s.interests == []
    assert s.unclear_fields == []


def test_travelstate_null_lists_coerced() -> None:
    # The perception model sometimes emits null for list fields.
    s = TravelState(interests=None, special_requests=None)
    assert s.interests == []
    assert s.special_requests == []


def test_travelstate_round_trip() -> None:
    s = TravelState(
        destination="Paris",
        start_date="2026-10-10",
        budget="$2500",
        travelers=1,
        interests=["museums", "cafes"],
        travel_style="relaxed",
    )
    data = s.model_dump()
    assert data["destination"] == "Paris"
    assert data["interests"] == ["museums", "cafes"]
    assert TravelState(**data) == s


def test_appstate_append_only_reducers() -> None:
    # The reducer semantics live in the graph runtime, but the field types must
    # accept list concatenation and default to empty lists.
    state = AppState(goal="trip to Rome")
    assert state.completed_tasks == []
    assert state.reflexion_history == []
    assert state.user_notes == []

    tr = TaskResult(agent="research_agent", step=1, output="found hotels")
    state.completed_tasks = state.completed_tasks + [tr]
    assert len(state.completed_tasks) == 1
    assert state.completed_tasks[0].output == "found hotels"


def test_plan_and_task() -> None:
    plan = Plan(
        reasoning="decompose",
        tasks=[
            Task(step=1, description="research", assigned_agent="research_agent"),
            Task(step=2, description="weather", assigned_agent="conditions_agent"),
        ],
    )
    assert plan.tasks[1].assigned_agent == "conditions_agent"
    assert plan.model_dump()["tasks"][0]["step"] == 1
