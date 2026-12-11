"""Application configuration loaded from environment variables and optional .env file."""

from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import List


def _load_dotenv(env_path: Path) -> None:
    """Load simple KEY=VALUE pairs from a .env file without overriding existing env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


ROOT_DIR = Path(__file__).resolve().parents[2]
_load_dotenv(ROOT_DIR / ".env")

_EPHEMERAL_SECRET = secrets.token_urlsafe(48)


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    app_host: str
    app_port: int
    secret_key: str
    token_ttl_hours: int
    allowed_origins: List[str]
    database_path: Path
    max_upload_size_bytes: int
    rate_limit_auth_per_minute: int
    rate_limit_api_per_minute: int
    ai_provider: str
    gemini_api_key: str
    gemini_model: str
    openai_api_key: str
    openai_model: str


def get_settings() -> Settings:
    """Build an immutable Settings instance from the current environment."""
    raw_secret = os.getenv("APP_SECRET_KEY", "").strip()
    if not raw_secret or raw_secret == "change-this-to-a-long-random-secret-in-production":
        secret_key = _EPHEMERAL_SECRET
    else:
        secret_key = raw_secret

    raw_origins = os.getenv(
        "ALLOWED_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000"
    )
    allowed_origins = [o.strip() for o in raw_origins.split(",") if o.strip()]

    db_rel = os.getenv("DATABASE_PATH", "data/career_platform.db")
    db_path = Path(db_rel)
    if not db_path.is_absolute():
        db_path = ROOT_DIR / db_path

    max_mb = max(1, int(os.getenv("MAX_UPLOAD_SIZE_MB", "5")))

    return Settings(
        app_name="RoleCraft AI — Career Intelligence Platform",
        app_env=os.getenv("APP_ENV", "development"),
        app_host=os.getenv("APP_HOST", "127.0.0.1"),
        app_port=int(os.getenv("APP_PORT", "8000")),
        secret_key=secret_key,
        token_ttl_hours=max(1, int(os.getenv("TOKEN_TTL_HOURS", "24"))),
        allowed_origins=allowed_origins,
        database_path=db_path,
        max_upload_size_bytes=max_mb * 1024 * 1024,
        rate_limit_auth_per_minute=max(5, int(os.getenv("RATE_LIMIT_AUTH_PER_MINUTE", "20"))),
        rate_limit_api_per_minute=max(20, int(os.getenv("RATE_LIMIT_API_PER_MINUTE", "120"))),
        ai_provider=os.getenv("AI_PROVIDER", "local").strip().lower(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip(),
    )
