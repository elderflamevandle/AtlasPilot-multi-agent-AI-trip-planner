"""Tests for application configuration loading."""

from __future__ import annotations

import pytest

from app.config import Settings


def test_settings_loads_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-key-123")
    monkeypatch.setenv("IMAGE_PROVIDER", "UNSPLASH")
    monkeypatch.setenv("ALLOWED_ORIGINS", "http://a.com, http://b.com")

    settings = Settings(_env_file=None)

    assert settings.groq_api_key == "test-key-123"
    # provider is normalized to lowercase
    assert settings.image_provider == "unsplash"
    assert settings.allowed_origins_list == ["http://a.com", "http://b.com"]


def test_allowed_origins_strips_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://site.com/, https://b.com")
    settings = Settings(_env_file=None)
    # Trailing slash removed so it matches the browser Origin header exactly.
    assert settings.allowed_origins_list == ["https://site.com", "https://b.com"]


def test_defaults_applied(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("IMAGE_PROVIDER", raising=False)
    monkeypatch.delenv("AGENT_MODEL", raising=False)

    settings = Settings(_env_file=None)

    assert settings.image_provider == "wikimedia"
    assert settings.agent_model == "openai/gpt-oss-120b"
    assert settings.evaluator_model == "qwen/qwen3.8-27b"


def test_require_groq_key_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    settings = Settings(_env_file=None)

    with pytest.raises(RuntimeError, match="GROQ_API_KEY is not set"):
        settings.require_groq_key()


def test_require_groq_key_returns_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "abc")
    settings = Settings(_env_file=None)

    assert settings.require_groq_key() == "abc"


def test_apply_langsmith_env_disabled_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LANGSMITH_TRACING_V2", raising=False)
    monkeypatch.delenv("LANGCHAIN_TRACING_V2", raising=False)
    settings = Settings(_env_file=None, GROQ_API_KEY="x")
    assert settings.apply_langsmith_env() is False


def test_apply_langsmith_env_enables_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import os

    for k in ("LANGCHAIN_TRACING_V2", "LANGCHAIN_API_KEY", "LANGCHAIN_PROJECT"):
        monkeypatch.delenv(k, raising=False)
    settings = Settings(
        _env_file=None,
        GROQ_API_KEY="x",
        LANGSMITH_TRACING=True,
        LANGSMITH_API_KEY="ls-key",
        LANGSMITH_PROJECT="MyProj",
    )
    assert settings.apply_langsmith_env() is True
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGCHAIN_API_KEY"] == "ls-key"
    assert os.environ["LANGCHAIN_PROJECT"] == "MyProj"


def test_apply_langsmith_env_needs_both_flag_and_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Tracing on but no key -> must not enable.
    settings = Settings(
        _env_file=None, GROQ_API_KEY="x", LANGSMITH_TRACING=True, LANGSMITH_API_KEY=""
    )
    assert settings.apply_langsmith_env() is False
