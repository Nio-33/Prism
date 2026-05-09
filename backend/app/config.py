from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    prism_env: str = "development"
    prism_api_base_url: str = "http://localhost:8000"
    prism_frontend_url: str = "http://localhost:3000"

    database_url: str = "postgresql+asyncpg://prism:prism@localhost:5432/prism"
    redis_url: str = "redis://localhost:6379/0"

    prism_rate_limit_per_hour: int = 60
    prism_domain_rate_limit_seconds: int = 60
    prism_history_retention_days: int = 365

    prism_webhook_secret: str | None = None
    resend_api_key: str | None = None
    sentry_dsn: str | None = None

    chromium_path: str = "/usr/bin/chromium"
    lighthouse_worker_concurrency: int = 2

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
