"""Application configuration management using Pydantic settings."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Central configuration loaded from environment variables and .env."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "MailMind"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "dev-only-change-before-production-000000000000"
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    FRONTEND_URL: str = "http://localhost:5173"

    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'backend' / 'mailmind.db').as_posix()}"

    TOKEN_ENCRYPTION_KEY: str = ""

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/gmail/callback"

    GMAIL_INITIAL_SYNC_MAX_RESULTS: int = 100
    EMAIL_CLASSIFIER_ARTIFACT_PATH: str = str(
        ROOT_DIR / "ml_artifacts" / "email_classifier_bundle.joblib"
    )
    CLASSIFICATION_UNCERTAIN_THRESHOLD: float = 0.55

    # Phase 2 External Job Discovery
    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    JOOBLE_API_KEY: str = ""
    JOB_SYNC_INTERVAL_MINUTES: int = 360
    JOB_API_CACHE_TTL_SECONDS: int = 900

    @property
    def gmail_oauth_configured(self) -> bool:
        """Return True when required Google OAuth client credentials are configured."""
        return bool(self.GOOGLE_CLIENT_ID.strip() and self.GOOGLE_CLIENT_SECRET.strip())


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()

