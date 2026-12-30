"""
PROOFLY Configuration
Loads settings strictly from environment variables / backend/.env.
Never hardcode production secrets or external API keys in source files.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "PROOFLY"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-insecure-change-me-in-env-before-production-use-64chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BACKEND_ROOT / 'proofly.db').as_posix()}"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    MAX_UPLOAD_MB: int = 20
    STORAGE_DIR: str = str(BACKEND_ROOT / "storage")
    DEFAULT_RETENTION_DAYS: int = 30

    TESSERACT_CMD: str = ""

    # Optional external provider credentials (empty = honest local/demo mode)
    HIVE_AI_API_KEY: str = ""
    SIGHTENGINE_API_USER: str = ""
    SIGHTENGINE_API_SECRET: str = ""
    OPENAI_COMPAT_API_KEY: str = ""
    DIGILOCKER_CLIENT_ID: str = ""
    DIGILOCKER_CLIENT_SECRET: str = ""
    DIGILOCKER_REDIRECT_URI: str = ""
    UNIVERSITY_VERIFY_API_URL: str = ""
    UNIVERSITY_VERIFY_API_KEY: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        if not p.is_absolute():
            p = (BACKEND_ROOT / p).resolve()
        return p

    @property
    def uploads_path(self) -> Path:
        return self.storage_path / "uploads"

    @property
    def artifacts_path(self) -> Path:
        return self.storage_path / "artifacts"

    @property
    def reports_path(self) -> Path:
        return self.storage_path / "reports"

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024

    def ensure_storage_dirs(self) -> None:
        for d in (self.storage_path, self.uploads_path, self.artifacts_path, self.reports_path):
            d.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_storage_dirs()
    return settings
