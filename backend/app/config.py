"""App settings — the only module that reads environment variables."""

from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """All configuration, sourced from real env vars or the repo-root .env file.

    Every field has a zero-credential default so the app boots with no .env at
    all (SQLite database, console email). See .env.example for
    documentation of each variable.
    """

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        extra="ignore",
    )

    database_url: str | None = None  # unset → SQLite fallback (see db.py)
    jwt_secret: str = "dev-only-secret-do-not-use-in-prod"
    jwt_expires_minutes: int = 8 * 60
    cookie_secure: bool = False  # set true behind HTTPS in production
    seed_attorney_email: str = "attorney@example.com"
    seed_attorney_password: str = "dev-password-change-me"
    email_provider: Literal["console", "resend"] = "console"
    resend_api_key: str | None = None
    resend_from_email: str = "ALMA Leads <onboarding@resend.dev>"
    attorney_email: str = "attorney@example.com"
    frontend_url: str = "http://localhost:3000"

    @field_validator("frontend_url")
    @classmethod
    def _strip_trailing_slash(cls, v: str) -> str:
        # Browser Origin headers never carry a trailing slash; an un-normalized
        # value would make CORS exact-match silently reject every request.
        return v.rstrip("/")


settings = Settings()
