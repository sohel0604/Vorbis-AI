from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Vorbis AI API"
    environment: str = "development"
    api_prefix: str = "/v1"
    app_secret: str = "development-only-change-me"
    access_token_minutes: int = 60 * 24
    backend_public_url: str = "http://localhost:8000"
    database_url: str = "sqlite+aiosqlite:///./vorbis.db"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"

    ai_provider: str = "openai"
    ai_fallback_enabled: bool = True
    openai_api_key: str | None = None
    openai_model: str = "gpt-5"
    openai_base_url: str | None = None

    recall_ai_api_key: str | None = None
    recall_ai_webhook_secret: str | None = None
    recall_ai_base_url: str = "https://us-west-2.recall.ai"
    figma_client_id: str | None = None
    figma_client_secret: str | None = None
    figma_access_token: str | None = None
    figma_webhook_secret: str | None = None
    github_app_id: str | None = None
    github_installation_id: str | None = None
    github_app_private_key: str | None = None
    github_webhook_secret: str | None = None
    vercel_access_token: str | None = None
    vercel_team_id: str | None = None
    s3_endpoint: str | None = None
    s3_region: str | None = None
    s3_bucket: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    model_config = SettingsConfigDict(
        env_file=("../.env.local", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
