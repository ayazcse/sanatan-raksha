"""
Centralised application configuration.

All configuration is read from environment variables (see `.env.example` at
the repo root). Nothing here is a secret by itself — defaults are safe for
local development only and MUST be overridden in staging/production via real
environment variables or a secrets manager.
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolved to an absolute path deliberately, not the literal string ".env".
# pydantic-settings' env_file is read relative to the *current working
# directory the process was started from*, not relative to this file. The
# documented dev workflow (docs/LOCAL_SETUP.md) runs `uvicorn`/`alembic`/the
# one-off scripts in `scripts/` from inside `backend/`, while `.env.example`
# — and the `.env` a developer copies it to — live at the repo root. Without
# this fix, a `.env` created at the repo root (exactly as instructed) would
# silently never be read once the working directory changed to `backend/`,
# and the app would fall back to defaults with no error. This was an actual
# bug, caught by testing the documented setup flow end-to-end rather than
# assuming it worked, not a hypothetical one.
_REPO_ROOT = Path(__file__).resolve().parents[3]
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    app_env: Literal["development", "staging", "production"] = "development"
    app_name: str = "Sanatan Raksha"
    app_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"
    log_level: str = "INFO"

    # --- Database ---
    database_url: str = "sqlite:///./dev.db"

    @property
    def sqlalchemy_database_url(self) -> str:
        """Use psycopg v3 for generic PostgreSQL URLs supplied by managed hosts."""
        url = self.database_url
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://"):]
        if url.startswith("postgresql://"):
            return "postgresql+psycopg://" + url[len("postgresql://"):]
        return url

    # --- Auth ---
    jwt_secret_key: str = "CHANGE_ME_TO_A_LONG_RANDOM_SECRET"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14

    initial_admin_email: str | None = None
    initial_admin_password: str | None = None

    # --- CORS ---
    cors_allowed_origins: str = "http://localhost:3000"

    # --- Storage ---
    storage_backend: Literal["local", "s3"] = "local"
    local_storage_dir: str = "./backend/uploads"
    max_upload_size_mb: int = 20
    allowed_upload_mime_types: str = "application/pdf,image/jpeg,image/png,image/webp"

    s3_bucket: str | None = None
    s3_region: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_endpoint_url: str | None = None

    # --- AI ---
    ai_provider: Literal["gemini", "openai_compatible", "none"] = "none"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"

    openai_compatible_base_url: str | None = None
    openai_compatible_api_key: str | None = None
    openai_compatible_model: str | None = None

    embedding_provider: Literal["gemini", "openai_compatible", "none"] = "none"
    embedding_model: str = "text-embedding-004"

    ai_max_requests_per_minute_per_user: int = 10
    ai_max_tokens_per_request: int = 2048

    # --- OCR ---
    ocr_engine: Literal["tesseract", "none"] = "tesseract"

    # --- Jobs ---
    job_queue_backend: Literal["in_process", "redis"] = "in_process"
    redis_url: str = "redis://localhost:6379/0"

    # --- ML ---
    # Where trained model artifacts (vectorizers, metadata) are written by
    # ml/training/*/train.py and read back by the inference services under
    # backend/app/services/ml/. Paths stored in the ml_models table are
    # relative to the repo root so they resolve the same in dev and prod.
    ml_models_dir: str = "./ml/models"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def allowed_mime_types_list(self) -> list[str]:
        return [m.strip() for m in self.allowed_upload_mime_types.split(",") if m.strip()]

    @property
    def is_ai_configured(self) -> bool:
        if self.ai_provider == "gemini":
            return bool(self.gemini_api_key)
        if self.ai_provider == "openai_compatible":
            return bool(self.openai_compatible_base_url and self.openai_compatible_api_key)
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
