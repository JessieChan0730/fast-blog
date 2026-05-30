"""Shared pytest fixtures.

Tests use SQLite in-memory (via aiosqlite) for speed and isolation. The
production app talks to MySQL, but the ORM models use `with_variant` so
MySQL-specific types (LONGTEXT, MEDIUMTEXT) fall back to TEXT under
SQLite without changes to the model code.
"""

from __future__ import annotations

import os
from pathlib import Path

# IMPORTANT: must run BEFORE any `from src.*` import — pydantic-settings
# captures the env file at module load time.
os.environ.setdefault("APP_ENV", "test")

from collections.abc import AsyncGenerator  # noqa: E402

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from fakeredis.aioredis import FakeRedis  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

import src.registry  # noqa: F401, E402
from src.core.config import settings  # noqa: E402
from src.core.database import Base, get_db  # noqa: E402
from src.core.redis import get_redis  # noqa: E402
from src.core.sensitive_words import get_sensitive_word_filter  # noqa: E402
from src.main import app  # noqa: E402

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(autouse=True)
def site_config_cache():
    from src.apps.site_config.services import clear_site_config_cache

    clear_site_config_cache()
    try:
        yield
    finally:
        clear_site_config_cache()


@pytest.fixture(autouse=True)
def sensitive_words_dir(tmp_path: Path):
    words_dir = tmp_path / "sensitive_words"
    words_dir.mkdir()
    (words_dir / "base.txt").write_text("BadWord\n", encoding="utf-8")
    (words_dir / "custom.txt").write_text("敏感词\n", encoding="utf-8")
    (words_dir / "whitelist.txt").write_text("", encoding="utf-8")

    original_dir = settings.SENSITIVE_WORDS_DIR
    settings.SENSITIVE_WORDS_DIR = str(words_dir)
    get_sensitive_word_filter.cache_clear()
    try:
        yield words_dir
    finally:
        settings.SENSITIVE_WORDS_DIR = original_dir
        get_sensitive_word_filter.cache_clear()


@pytest_asyncio.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    SessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    async with SessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def fake_redis() -> AsyncGenerator[FakeRedis, None]:
    """Per-test in-memory Redis. Decoded responses match production settings."""
    client = FakeRedis(decode_responses=True)
    try:
        yield client
    finally:
        await client.flushall()
        await client.aclose()


@pytest_asyncio.fixture
async def client(
    db_session: AsyncSession, fake_redis: FakeRedis
) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    async def _override_get_redis() -> FakeRedis:
        return fake_redis

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_redis] = _override_get_redis
    transport = ASGITransport(app=app)
    try:
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac
    finally:
        app.dependency_overrides.clear()
