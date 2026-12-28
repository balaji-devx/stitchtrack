from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=("../../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "StitchTrack"
    app_env: str = "development"
    app_timezone: str = "Asia/Kolkata"
    debug: bool = False

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_v1_prefix: str = "/api/v1"

    secret_key: str = "dev-only-insecure-secret-change-in-production-32bytes"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = "postgresql+psycopg://stitchtrack:stitchtrack_dev_password@localhost:5432/stitchtrack"

    upload_dir: str = "../../uploads"
    max_upload_size_mb: int = 5

    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:notifications@stitchtrack.local"

    ml_artifacts_dir: str = "../../ml/artifacts"
    ml_min_training_samples: int = 30
    ml_model_version: str = "baseline-v1"

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, v: str) -> str:
        return v.strip()

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir).resolve()

    @property
    def ml_artifacts_path(self) -> Path:
        return Path(self.ml_artifacts_dir).resolve()


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
