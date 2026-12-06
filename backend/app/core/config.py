from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "APIx — India's Real-Time Airfare Price Index"
    app_version: str = "1.0.0"
    app_env: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = "sqlite:///./apix.db"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret_key: str = "dev-only-insecure-secret-change-in-production-sih26056-binary-beasts"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    dev_admin_email: str = "admin@apix.gov.in"
    dev_admin_password: str = "Admin@APIx2026"
    dev_analyst_email: str = "analyst@apix.gov.in"
    dev_analyst_password: str = "Analyst@APIx2026"

    synthetic_demo_mode: bool = True
    enable_scheduler: bool = True
    collection_interval_minutes: int = 360
    respect_robots_txt: bool = True
    request_timeout_seconds: int = 15
    max_retry_attempts: int = 3
    rate_limit_per_minute: int = 180

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

