"""Application settings loaded from environment variables and .env files."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

RODIUM_BASE_URL = "https://api.rodiumai.io/v1"

# backend/app/core/config.py -> backend/.env (works regardless of the current working directory)
BACKEND_ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


class Settings(BaseSettings):
    """Runtime configuration for the JuryMind backend.

    All AI calls (LLM insights and speech-to-text) go through RodiumAI.
    A single key is enough: set RODIUM_API_KEY (or RODIUMAI_API_KEY, or LLM_API_KEY).
    """

    model_config = SettingsConfigDict(
        env_file=(BACKEND_ENV_FILE, ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "JuryMind AI Backend"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./jurymind.db"
    secret_key: str = "change_this_secret_key_in_production"
    cors_origins: str = "*"
    # Single RodiumAI key used for everything. RODIUM_API_KEY takes precedence,
    # RODIUMAI_API_KEY is an alias, LLM_API_KEY is the fallback.
    rodium_api_key: str = ""
    rodiumai_api_key: str = ""
    llm_api_key: str | None = None
    llm_base_url: str = RODIUM_BASE_URL
    llm_model: str = "openai/gpt-4o"
    llm_timeout_seconds: float = 30.0
    # Legacy: only used as a last-resort key if no RodiumAI key is set.
    openai_api_key: str | None = None
    transcription_base_url: str = RODIUM_BASE_URL
    transcription_model: str = "whisper-1"
    transcription_language: str = "fr"
    transcription_timeout_seconds: float = 60.0
    transcription_max_upload_bytes: int = 25 * 1024 * 1024

    @property
    def resolved_api_key(self) -> str | None:
        """Return the single API key to use for RodiumAI (RODIUM_API_KEY > RODIUMAI_API_KEY > LLM_API_KEY > OPENAI_API_KEY)."""
        return (
            self.rodium_api_key
            or self.rodiumai_api_key
            or self.llm_api_key
            or self.openai_api_key
            or None
        )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return CORS origins as a list, parsed from a comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
