"""Application configuration, loaded from environment variables.

All secrets and tunables live here so the rest of the codebase never reads
``os.environ`` directly. In the original notebooks these came from
``google.colab.userdata``; here they come from the process environment (a local
``.env`` file in development, platform env vars in production).
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ImageProvider = Literal["unsplash", "pexels", "wikimedia"]


class Settings(BaseSettings):
    """Typed application settings.

    Reads from the environment and an optional ``.env`` file. A missing
    ``GROQ_API_KEY`` is treated as a hard error because every live model call
    depends on it.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- Required ----
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")

    # ---- Database ----
    supabase_db_url: str = Field(default="", alias="SUPABASE_DB_URL")

    # ---- Image provider ----
    image_provider: ImageProvider = Field(default="wikimedia", alias="IMAGE_PROVIDER")
    unsplash_access_key: str = Field(default="", alias="UNSPLASH_ACCESS_KEY")
    pexels_api_key: str = Field(default="", alias="PEXELS_API_KEY")

    # ---- CORS ----
    allowed_origins: str = Field(
        default="http://localhost:3000", alias="ALLOWED_ORIGINS"
    )

    # ---- Models ----
    agent_model: str = Field(default="openai/gpt-oss-120b", alias="AGENT_MODEL")
    evaluator_model: str = Field(default="qwen/qwen3.8-27b", alias="EVALUATOR_MODEL")

    # ---- LangSmith (optional) ----
    langsmith_tracing: bool = Field(default=False, alias="LANGSMITH_TRACING")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(
        default="ATLAS-Travel-Planning-Project", alias="LANGSMITH_PROJECT"
    )
    langsmith_endpoint: str = Field(
        default="https://api.smith.langchain.com", alias="LANGSMITH_ENDPOINT"
    )

    @field_validator("image_provider", mode="before")
    @classmethod
    def _normalize_provider(cls, v: str) -> str:
        return v.lower().strip() if isinstance(v, str) else v

    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse the comma-separated origins into a clean list.

        Trailing slashes are stripped because a browser's Origin header never
        includes one; allowing ``https://site.com/`` in config would otherwise
        silently fail to match the real origin ``https://site.com``.
        """
        return [
            o.strip().rstrip("/")
            for o in self.allowed_origins.split(",")
            if o.strip()
        ]

    def require_groq_key(self) -> str:
        """Return the Groq key or raise a clear error if it is missing."""
        if not self.groq_api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Add it to your environment or .env file. "
                "The agent cannot make any model calls without it."
            )
        return self.groq_api_key

    def apply_langsmith_env(self) -> bool:
        """Push LangSmith settings into os.environ so LangChain/LangGraph pick
        them up. LangChain reads these raw env vars itself to enable tracing;
        pydantic-settings alone would not expose them that way.

        Returns True if tracing was enabled.
        """
        import os

        if not (self.langsmith_tracing and self.langsmith_api_key):
            return False
        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGCHAIN_TRACING_V2"] = "true"  # older/compat flag
        os.environ["LANGSMITH_API_KEY"] = self.langsmith_api_key
        os.environ["LANGCHAIN_API_KEY"] = self.langsmith_api_key
        os.environ["LANGSMITH_PROJECT"] = self.langsmith_project
        os.environ["LANGCHAIN_PROJECT"] = self.langsmith_project
        os.environ["LANGSMITH_ENDPOINT"] = self.langsmith_endpoint
        os.environ["LANGCHAIN_ENDPOINT"] = self.langsmith_endpoint
        return True


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance.

    Cached so the ``.env`` file is read once per process. Tests that need to
    change the environment should call ``get_settings.cache_clear()``.
    """
    return Settings()
