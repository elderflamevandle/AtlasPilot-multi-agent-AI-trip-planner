"""LLM factory.

Builds ``ChatGroq`` instances for the two roles the notebooks used:

* the **agent** model (``openai/gpt-oss-120b``) — planning, tool-calling,
  synthesis;
* the **evaluator** model (``qwen/qwen3.8-27b``) — the Reflexion judge, a
  deliberately different model so it does not grade its own habits.

Both run at ``temperature=0`` for determinism. Model IDs come from settings so
they can be overridden without code changes.
"""

from __future__ import annotations

from functools import lru_cache

from langchain_groq import ChatGroq

from app.config import get_settings


def build_agent_llm() -> ChatGroq:
    """The planning / tool-calling / synthesis model."""
    settings = get_settings()
    return ChatGroq(
        model=settings.agent_model,
        api_key=settings.require_groq_key(),
        temperature=0,
    )


def build_evaluator_llm() -> ChatGroq:
    """The Reflexion evaluator model (different from the agent model)."""
    settings = get_settings()
    return ChatGroq(
        model=settings.evaluator_model,
        api_key=settings.require_groq_key(),
        temperature=0,
    )


@lru_cache
def get_agent_llm() -> ChatGroq:
    return build_agent_llm()


@lru_cache
def get_evaluator_llm() -> ChatGroq:
    return build_evaluator_llm()
