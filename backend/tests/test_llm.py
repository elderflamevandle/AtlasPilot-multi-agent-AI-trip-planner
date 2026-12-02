"""Tests for the LLM factory. No network calls are made."""

from __future__ import annotations

import pytest

import app.config as config_mod
import app.agent.llm as llm_mod


@pytest.fixture(autouse=True)
def _clear_caches(monkeypatch: pytest.MonkeyPatch):
    config_mod.get_settings.cache_clear()
    llm_mod.get_agent_llm.cache_clear()
    llm_mod.get_evaluator_llm.cache_clear()
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("AGENT_MODEL", "openai/gpt-oss-120b")
    monkeypatch.setenv("EVALUATOR_MODEL", "qwen/qwen3.8-27b")
    yield
    config_mod.get_settings.cache_clear()
    llm_mod.get_agent_llm.cache_clear()
    llm_mod.get_evaluator_llm.cache_clear()


def test_agent_llm_uses_configured_model() -> None:
    llm = llm_mod.build_agent_llm()
    assert llm.model_name == "openai/gpt-oss-120b"
    # ChatGroq clamps a requested temperature of 0 to a tiny epsilon.
    assert llm.temperature < 1e-6


def test_evaluator_llm_uses_configured_model() -> None:
    llm = llm_mod.build_evaluator_llm()
    assert llm.model_name == "qwen/qwen3.8-27b"


def test_missing_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    # build_agent_llm uses the get_settings imported into llm.py's namespace;
    # patch it there to ignore any developer .env and force an empty key.
    monkeypatch.setattr(
        llm_mod, "get_settings", lambda: config_mod.Settings(_env_file=None, GROQ_API_KEY="")
    )
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        llm_mod.build_agent_llm()
