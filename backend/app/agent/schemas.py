"""Pydantic schemas for the travel-planning agent.

Ported from notebooks p1/p4/p5. Notebook bugs fixed on port:

* ``destination`` was typed ``str`` with ``default=None`` (contradictory); it is
  now ``Optional[str]`` as the perception layer may legitimately leave it unset.
* ``currency`` was typed ``Optional[float]`` with a ``desciption=`` typo; it is a
  currency *code*, so it is now ``Optional[str]`` with a correct ``description``.
* The ``operator.add`` reducers on the append-only state fields are preserved
  exactly, since the graph relies on those fields accumulating across nodes.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator

AgentName = Literal["research_agent", "conditions_agent", "budget_agent"]


class TravelState(BaseModel):
    """Structured travel request extracted from a user's free-text message."""

    origin: Optional[str] = Field(
        default=None,
        description="City, airport, or location where the traveller begins the trip.",
    )
    destination: Optional[str] = Field(
        default=None,
        description="Main city, region, or location where the traveller ends the trip.",
    )
    start_date: Optional[str] = Field(
        default=None, description="Trip start or departure date if mentioned."
    )
    end_date: Optional[str] = Field(
        default=None, description="Trip end or arrival date if mentioned."
    )
    budget: Optional[str] = Field(
        default=None,
        description="Approximate total budget for the trip if the user provides one.",
    )
    currency: Optional[str] = Field(
        default=None,
        description="Currency code associated with the budget, e.g. USD, EUR.",
    )
    travelers: Optional[int] = Field(
        default=None, description="Number of people travelling, if mentioned."
    )
    interests: list[str] = Field(
        default_factory=list,
        description="Activities or experiences the traveller is interested in.",
    )
    travel_style: Optional[str] = Field(
        default=None,
        description="Travel style such as budget, luxury, adventure, family, cultural.",
    )
    pace: Optional[str] = Field(
        default=None,
        description="Preferred itinerary pace, such as relaxed, balanced or packed.",
    )
    accommodation_preferences: list[str] = Field(
        default_factory=list,
        description="Accommodation preferences such as hotel type, location, amenities.",
    )
    transportation_preferences: list[str] = Field(
        default_factory=list,
        description="Preferred transportation such as transit, rental car, train, flight.",
    )
    existing_bookings: list[str] = Field(
        default_factory=list,
        description="Arrangements already booked, such as flights, hotels or activities.",
    )
    special_requests: list[str] = Field(
        default_factory=list,
        description="Additional travel requirements or constraints.",
    )
    unclear_fields: list[str] = Field(
        default_factory=list,
        description="Fields that are ambiguous, conflicting, or low confidence.",
    )

    @field_validator(
        "interests",
        "accommodation_preferences",
        "transportation_preferences",
        "existing_bookings",
        "special_requests",
        "unclear_fields",
        mode="before",
    )
    @classmethod
    def _null_to_empty_list(cls, v: Any) -> Any:
        return [] if v is None else v


class Task(BaseModel):
    """A single planned step assigned to one specialized executor agent."""

    step: int
    description: str
    assigned_agent: AgentName


class Plan(BaseModel):
    """The planner's decomposition of the goal into ordered tasks."""

    reasoning: str
    tasks: list[Task]


class TaskResult(BaseModel):
    """The output of one executor running one task."""

    agent: str
    step: int
    output: str
    success: bool = True
    note: Optional[str] = None


class AppState(BaseModel):
    """The graph's shared state.

    ``completed_tasks``, ``reflexion_history`` and ``user_notes`` use
    ``operator.add`` reducers: LangGraph merges parallel/returned updates by
    concatenation, so these fields only ever grow. This is deliberate — it keeps
    a full audit trail of what each executor produced and how reflexion scored
    each draft.
    """

    goal: str
    perception: Optional[TravelState] = None
    plan: Optional[Plan] = None
    completed_tasks: Annotated[list[TaskResult], operator.add] = Field(
        default_factory=list
    )
    final_output: Optional[str] = None
    replan_count: int = 0
    needs_replan: bool = False

    # Reflexion loop (notebook p5)
    draft: Optional[str] = None
    critique: Optional[str] = None
    reflexion_score: int = 0
    reflexion_attempts: int = 0
    reflexion_history: Annotated[list[dict], operator.add] = Field(
        default_factory=list
    )
    user_notes: Annotated[list[str], operator.add] = Field(default_factory=list)
