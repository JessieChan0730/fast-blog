# Repository Guidelines

## Project Structure & Module Organization
`src/` contains the FastAPI application. `src/main.py` is the app entrypoint, `src/api.py` wires routers, and `src/registry.py` imports model modules so SQLAlchemy relationships and Alembic discovery stay consistent. Shared infrastructure lives in `src/core/` (`config.py`, `database.py`, `deps.py`, `security.py`). Business domains belong in `src/apps/<domain>/` and follow the existing split: `models.py`, `schemas.py`, `routes.py`, and optional `services.py`. Tests live in `tests/`; migrations live in `alembic/versions/`; operational scripts live in `scripts/`. Docker and compose deployment files are centralized at the repository root and under `deploy/`.

## Build, Test, and Development Commands
Use `uv` for local workflow.

- `uv sync` installs runtime and dev dependencies into the local environment.
- `APP_ENV=dev uv run fastapi dev src/main.py` starts the API with reload.
- `APP_ENV=dev uv run alembic upgrade head` applies committed migrations.
- `APP_ENV=dev uv run python -m scripts.init` seeds RBAC data.
- `APP_ENV=dev uv run python -m scripts.create_superuser` creates the bootstrap admin.
- `APP_ENV=test uv run pytest` runs the test suite against in-memory SQLite.
- `uv run ruff check .` runs linting.
- `uv run ruff format --check .` checks formatting.
- `APP_ENV=test uv run pytest --cov=src --cov-report=term-missing` runs tests with coverage output.

## Coding Style & Naming Conventions
Target Python 3.12, keep lines within Ruff's `100` character limit, and use 4-space indentation. Follow the current module pattern: domain packages are lowercase, Pydantic schema classes use `*Create`, `*Read`, `*Update`, and route handlers use descriptive `*_endpoint` names. Prefer type hints throughout and keep router registration centralized in `src/api.py`.

## Testing Guidelines
Tests use `pytest`, `pytest-asyncio`, and `httpx.AsyncClient`. Name files `tests/test_*.py` to match `pyproject.toml`. Reuse fixtures from `tests/conftest.py`; they already override the database dependency and build tables in SQLite memory. There is no enforced coverage threshold, so new work should at least cover route behavior, service logic, and model regressions touched by the change.

## Commit & Pull Request Guidelines
Recent history uses Conventional Commit prefixes such as `feat:` and `fix:` with short imperative summaries. Keep commits focused and include Alembic revisions in the same commit as model changes. Pull requests should describe the behavior change, list any required env or migration steps, and include example requests or screenshots when API docs or admin flows change.

## Database & Configuration Notes
Do not create a new Alembic revision unless you changed models. For config, use `.env.example` as the reference, keep secrets out of version control, and set `APP_ENV` explicitly (`dev`, `test`, or `prod`) before running commands.

## Quality Gates
Shared Husky hooks live at the repository root and dispatch by changed path. `blog-api/**` changes run Ruff and pytest; `blog-view/**` changes run the frontend checks; `commit-msg` is global and enforces Conventional Commits. See [`CONTRIBUTING.md`](../CONTRIBUTING.md) for the exact local and CI commands.
