# syntax=docker/dockerfile:1.7

# ---- Builder ----------------------------------------------------------------
FROM python:3.12-slim AS builder

# uv: fast pure-Rust package manager
COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Install dependencies first (cache layer)
COPY blog-api/pyproject.toml ./
COPY blog-api/uv.lock* ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --no-install-project --frozen 2>/dev/null || \
    uv sync --no-dev --no-install-project

# Now copy source and install the project
COPY blog-api/ ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --no-dev --frozen 2>/dev/null || uv sync --no-dev

# ---- Runtime ----------------------------------------------------------------
FROM python:3.12-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /app /app
COPY deploy/api/docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
COPY deploy/api/docker-init.sh /usr/local/bin/docker-init.sh

RUN chmod +x /usr/local/bin/docker-entrypoint.sh /usr/local/bin/docker-init.sh \
    && mkdir -p /app/static-seed \
    && cp -a /app/static/. /app/static-seed/

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=prod

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/health || exit 1

ENTRYPOINT ["sh", "/usr/local/bin/docker-entrypoint.sh"]

CMD ["gunicorn", "src.main:app", \
     "-w", "4", \
     "-k", "uvicorn.workers.UvicornWorker", \
     "-b", "0.0.0.0:8000", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
