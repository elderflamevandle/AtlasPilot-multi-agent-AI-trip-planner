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
