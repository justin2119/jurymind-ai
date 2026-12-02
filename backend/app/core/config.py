"""Application settings loaded from environment variables and .env files."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the JuryMind backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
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
    llm_api_key: str | None = None
    llm_base_url: str = "https://api.rodiumai.io/v1"
    llm_model: str = "openai/gpt-4o"
    llm_timeout_seconds: float = 30.0
    openai_api_key: str | None = None
    transcription_model: str = "whisper-1"
    transcription_language: str = "fr"
    transcription_timeout_seconds: float = 60.0
    transcription_max_upload_bytes: int = 25 * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        """Return CORS origins as a list, parsed from a comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
