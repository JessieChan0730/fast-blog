"""Application settings.

Loads `.env.<APP_ENV>` from the project root. Switch environments by
setting `APP_ENV=prod` (or `dev`, `test`) before the process starts.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_APP_ENV = os.getenv("APP_ENV", "dev")
# Anchor to project root (../../ from this file) so the env file resolves the
# same way regardless of the cwd uvicorn / pytest / scripts are launched from.
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _PROJECT_ROOT / f".env.{_APP_ENV}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App ---------------------------------------------------------------
    APP_NAME: str = "Blog API"
    APP_ENV: Literal["dev", "prod", "test"] = "dev"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    APP_PREFIX: str = "/api/v1"

    # --- CORS --------------------------------------------------------------
    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["*"])

    # --- Database (MySQL) --------------------------------------------------
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "blog"
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20

    # --- JWT ---------------------------------------------------------------
    JWT_SECRET_KEY: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    # Reset link in the password-recovery email is single-use and short-lived.
    JWT_PASSWORD_RESET_EXPIRE_MINUTES: int = 30

    # --- Mail (SMTP) -------------------------------------------------------
    # Django-style settings; consumed by `src/core/email.py`. Leave blank in
    # `.env.dev` and the password-reset endpoint will silently no-op the send
    # (route still returns 204 to avoid account enumeration).
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = ""
    MAIL_FROM_NAME: str = "Blog"
    MAIL_SERVER: str = ""
    MAIL_PORT: int = 587
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    MAIL_TIMEOUT: int = 30

    # --- Frontend (used to build links emailed to users) -------------------
    FRONTEND_BASE_URL: str = "http://localhost:5999"
    PASSWORD_RESET_PATH: str = "/auth/reset-password"

    # --- Static ------------------------------------------------------------
    STATIC_DIR: str = "static"
    STATIC_URL: str = "/static"

    # --- Sensitive words ---------------------------------------------------
    SENSITIVE_WORDS_DIR: str = "resources/sensitive_words.local"

    # --- Profile bootstrap (only read by scripts/init.py) ------------------
    PROFILE_NICKNAME: str = ""
    PROFILE_AVATAR: str = ""
    PROFILE_SIGNATURE: str = ""
    PROFILE_BIO: str = ""
    PROFILE_LOCATION: str = ""
    PROFILE_MBTI: str = ""
    PROFILE_JOB: str = ""
    PROFILE_TAGS: str = ""
    CONTACT_X: str = ""
    CONTACT_INS: str = ""
    CONTACT_STEAM: str = ""
    CONTACT_GITHUB: str = ""

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"mysql+pymysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
