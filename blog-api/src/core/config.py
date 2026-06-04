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
    # Legacy fallback expiry for `create_password_reset_token` when no
    # explicit override is passed. The code-based flow uses the shorter
    # `JWT_PASSWORD_RESET_AFTER_CODE_EXPIRE_MINUTES` below.
    JWT_PASSWORD_RESET_EXPIRE_MINUTES: int = 30
    # Reset JWT minted *after* a successful verification-code submission.
    # Intentionally short — the user is mid-flow on the reset page, so 5
    # minutes is enough headroom.
    JWT_PASSWORD_RESET_AFTER_CODE_EXPIRE_MINUTES: int = 5

    # --- Redis -------------------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"
    # TTL of the 6-digit verification code stored under
    # `pwd_reset:code:{user_id}`.
    PASSWORD_RESET_CODE_TTL_SECONDS: int = 300
    # Per-user cooldown between `/auth/password/forgot` calls. Prevents
    # spamming admins (or the user themselves) with reset notifications.
    PASSWORD_RESET_COOLDOWN_SECONDS: int = 60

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

    # --- Static ------------------------------------------------------------
    STATIC_DIR: str = "static"
    STATIC_URL: str = "/static"

    # --- Upload storage ----------------------------------------------------
    STORAGE_TYPE: str = "local"

    ALIYUN_OSS_ACCESS_KEY_ID: str = ""
    ALIYUN_OSS_ACCESS_KEY_SECRET: str = ""
    ALIYUN_OSS_BUCKET: str = ""
    ALIYUN_OSS_ENDPOINT: str = ""
    ALIYUN_OSS_DOMAIN: str = ""

    TENCENT_COS_SECRET_ID: str = ""
    TENCENT_COS_SECRET_KEY: str = ""
    TENCENT_COS_REGION: str = ""
    TENCENT_COS_BUCKET: str = ""
    TENCENT_COS_DOMAIN: str = ""

    # --- Dynamic site config ----------------------------------------------
    SITE_COPYRIGHT_TEXT: str = ""
    SITE_ICP_RECORD: str = ""
    # Used to encrypt secret values stored in `site_config`. Set this in
    # production before saving COS/OSS keys from the CMS.
    SITE_CONFIG_SECRET_KEY: str = ""
    SITE_CONFIG_CACHE_TTL_SECONDS: int = 60

    # --- Scheduled tasks ----------------------------------------------------
    SCHEDULED_TASK_DEFAULT_TIMEOUT_SECONDS: int = 300
    SCHEDULED_TASK_LOG_MAX_CHARS: int = 65_536
    SCHEDULED_TASK_POLL_SECONDS: int = 30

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
    CONTACT_TWITTER: str = ""
    CONTACT_INSTAGRAM: str = ""
    CONTACT_STEAM: str = ""
    CONTACT_GITHUB: str = ""
    # Legacy aliases kept so older .env files still bootstrap canonical keys.
    CONTACT_X: str = ""
    CONTACT_INS: str = ""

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
