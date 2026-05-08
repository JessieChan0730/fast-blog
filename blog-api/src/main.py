"""FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

import src.registry  # noqa: F401  -- load every models module so cross-app relationships resolve at mapper init
from src.api import api_router
from src.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG,
    lifespan=lifespan,
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files; the dir is created at startup if missing so dev/test never
# crash on a fresh checkout.
_static_dir = Path(settings.STATIC_DIR)
_static_dir.mkdir(parents=True, exist_ok=True)
app.mount(
    settings.STATIC_URL,
    StaticFiles(directory=str(_static_dir)),
    name="static",
)

app.include_router(api_router, prefix=settings.APP_PREFIX)


@app.exception_handler(HTTPException)
async def http_exception_handler(
    request: Request, exc: HTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "err": exc.detail},
        headers=exc.headers,
    )


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "env": settings.APP_ENV}
