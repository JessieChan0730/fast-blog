"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import src.registry  # noqa: F401  -- load every models module so cross-app relationships resolve at mapper init
from src.api import api_router
from src.core.config import settings
from src.core.exception_handlers import register_exception_handlers
from src.core.i18n import (
    parse_accept_language,
    parse_email_locale,
    reset_email_locale,
    reset_locale,
    set_email_locale,
    set_locale,
)
from src.core.redis import close_redis, init_redis
from src.core.sensitive_words import get_sensitive_word_filter


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Build the sensitive-word trie up front so the first comment isn't
    # the request that pays for file IO + trie construction.
    get_sensitive_word_filter()
    await init_redis(app)
    try:
        yield
    finally:
        await close_redis(app)


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
    lifespan=lifespan,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

# 注册异常处理函数
register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def locale_middleware(request: Request, call_next) -> Response:
    accept_language = request.headers.get("accept-language")
    locale_token = set_locale(parse_accept_language(accept_language))
    email_locale_token = set_email_locale(parse_email_locale(accept_language))
    try:
        return await call_next(request)
    finally:
        reset_email_locale(email_locale_token)
        reset_locale(locale_token)


# Static files; resolve relative paths from the backend project root so the
# mounted directory does not depend on where uvicorn was launched from.
_static_dir = Path(settings.STATIC_DIR)
if not _static_dir.is_absolute():
    _static_dir = Path(__file__).resolve().parents[1] / _static_dir
_static_dir.mkdir(parents=True, exist_ok=True)
app.mount(
    settings.STATIC_URL,
    StaticFiles(directory=str(_static_dir)),
    name="static",
)

app.include_router(api_router, prefix=settings.APP_PREFIX)


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.APP_ENV}
