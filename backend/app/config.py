"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE_URL = (
    "sqlite:////tmp/syllabus_analyzer.db"
    if os.getenv("VERCEL")
    else f"sqlite:///{(BACKEND_DIR / 'syllabus_analyzer.db').as_posix()}"
)


class Settings(BaseSettings):
    """Typed application settings."""

    app_name: str = "AI Syllabus Analyzer"
    app_version: str = "1.0.0"
    environment: str = "development"

    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_primary_model: str = "openrouter/free"
    openrouter_fallback_model: str = "nvidia/nemotron-3.5-super-vl:free"

    database_url: str = DEFAULT_DATABASE_URL
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    max_upload_mb: int = 15
    ocr_dpi: int = 200
    tesseract_cmd: str = ""

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def normalized_database_url(self) -> str:
        """Normalize postgres:// URLs for SQLAlchemy 2 + psycopg."""
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return "postgresql+psycopg://" + url[len("postgres://") :]
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return "postgresql+psycopg://" + url[len("postgresql://") :]
        return url

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_max_upload_mb(self) -> int:
        """Keep uploads below Vercel's serverless request-body limit."""
        return min(self.max_upload_mb, 4) if os.getenv("VERCEL") else self.max_upload_mb

    @property
    def max_upload_bytes(self) -> int:
        """Maximum allowed upload size in bytes."""
        return self.effective_max_upload_mb * 1024 * 1024

    @property
    def database_backend(self) -> str:
        """Describe the configured database without exposing credentials."""
        if self.normalized_database_url.startswith("postgresql"):
            return "postgresql"
        return "temporary-sqlite" if os.getenv("VERCEL") else "sqlite"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
