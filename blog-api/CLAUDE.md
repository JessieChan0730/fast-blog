# blog-api

FastAPI backend for the blog. Read this file before making structural
changes — it captures decisions that aren't obvious from the code.

## Stack

- **Python 3.12**, **FastAPI**, **SQLAlchemy 2.0 async**, **MySQL 8.4**
- **Redis 7.4** (forgot-password code storage; required by `init_redis` in lifespan)
- **Alembic** for migrations
- **uv** for dependency management (`pyproject.toml` + `uv.lock`)
- **passlib + bcrypt** for password hashing, **python-jose** for JWT
- **pytest + pytest-asyncio + httpx** for tests (SQLite in-memory + **fakeredis**)
- **Gunicorn + UvicornWorker** in Docker, **Nginx** in front of the API
- Static uploads served by `StaticFiles` for now; image-host integration
  comes later via `site_config`.

## Layout

Django-style: each business unit is its own app under `src/apps/`, owning
its `models.py`, `schemas.py`, and `routes.py`. Routers are wired up
centrally in `src/api.py` so `src/main.py` only knows about a single
`api_router`.

```
blog-api/
├── pyproject.toml          # uv-managed deps + pytest/ruff config
├── alembic.ini             # alembic config; URL is overridden in env.py
├── alembic/
│   ├── env.py              # async migrations; imports src.registry
│   ├── script.py.mako
│   └── versions/
├── .env.example            # documents every variable
├── .env.dev                # dev defaults (committed; no secrets)
├── .env.prod.example       # prod template (copy to .env.prod, fill, gitignore)
├── static/                 # served by StaticFiles + nginx
├── src/
│   ├── main.py             # FastAPI app, CORS, StaticFiles, /health
│   ├── api.py              # central APIRouter (each app router included here)
│   ├── registry.py         # imports every models.py so Base.metadata is complete
│   ├── core/
│   │   ├── config.py       # pydantic-settings; reads .env.<APP_ENV>
│   │   ├── database.py     # async engine, sessionmaker, Base, big_int_pk()
│   │   ├── mixins.py       # CreatedAtMixin, TimestampMixin, SoftDeleteMixin
│   │   ├── constants.py    # status enums (UserStatus, BlogStatus, ...)
│   │   ├── security.py     # hash_password, verify_password, JWT helpers
│   │   └── deps.py         # FastAPI dependencies (DBSession, future RBAC)
│   └── apps/
│       ├── user/           # User, Role, Permission, user_role, role_permission
│       ├── tag/            # Tag (shared by blog, photo, profile)
│       ├── profile/        # Profile (singleton), ProfileContact, ProfileTag
│       ├── category/       # Category (blog | photo, type-discriminated)
│       ├── blog/           # Blog, BlogStat, blog_tag
│       ├── comment/        # Comment (self-ref via parent_id + root_id)
│       ├── photo/          # Photo, photo_tag
│       ├── friend_link/    # FriendLink (with moderation status)
│       ├── site_config/    # KV store for CMS-tweakable settings
│       ├── media/          # Uploaded files (image host abstraction later)
│       ├── notification/   # In-app notifications (e.g. password-reset notices)
│       └── operation_log/  # Admin audit log (no FK to user, intentional)
└── tests/
    ├── conftest.py         # in-memory SQLite engine + httpx AsyncClient
    ├── test_health.py
    └── test_models.py      # ORM round-trip + relationship coverage
```

Docker deployment files are centralized outside this directory:

- `../deploy/api/Dockerfile` builds the API image.
- `../deploy/api/docker-entrypoint.sh` seeds static files on container start.
- `../deploy/api/docker-init.sh` runs migration/init/superuser bootstrap.
- `../docker-compose.dev.yml` runs the backend dev stack.
- `../docker-compose.prod.yml` runs the full production stack.

## Conventions and gotchas

- **PK type.** Use `big_int_pk()` (defined in `src/core/database.py`) for
  every auto-increment primary key. It produces `BIGINT` on MySQL and
  falls back to `INTEGER` on SQLite, which is required because SQLite
  only honors `AUTOINCREMENT` on `INTEGER PRIMARY KEY`.
- **Reserved column names.** `Permission.group` and `SiteConfig.group`
  are intentional; SQLAlchemy quotes the column in DDL so it round-trips
  fine on MySQL.
- **MySQL-specific text types.** `Blog.content` uses `LONGTEXT` and
  `Profile.bio` uses `MEDIUMTEXT`, both wrapped with
  `Text().with_variant(...)` so SQLite tests don't blow up.
- **Profile is a singleton.** Constrain to `id = 1` at the application
  layer (CMS only edits id=1); the schema does not enforce it.
- **Comment threading.** Always set `root_id` to the top-level ancestor
  (top-level comments set `root_id = self.id` after insert). The API
  fetches a thread by filtering on `root_id`, not by recursing parents.
- **High-frequency counters.** `view_count` / `like_count` live on
  `blog_stat`, not on `blog`. Increment in Redis and flush back here
  on a schedule once Redis lands.
- **Soft delete.** `deleted_at` is on `User`, `Blog`, `Photo`. All
  queries must filter `deleted_at IS NULL` (do this once in a base
  repository or query helper rather than sprinkling it everywhere).
- **Audit log retention.** `operation_log.user_id` is intentionally not
  a foreign key — log rows must outlive the user who produced them.
- **Tests.** Run `APP_ENV=test uv run pytest`. The conftest sets up an
  in-memory SQLite DB per test via `aiosqlite` and overrides `get_db`
  on the FastAPI app instance.

## Environments

`APP_ENV` selects which `.env.<env>` file `pydantic-settings` loads, at
process start. Three environments are supported:

| `APP_ENV` | File              | Notes                                       |
| --------- | ----------------- | ------------------------------------------- |
| `dev`     | `.env.dev`        | committed, no real secrets, MySQL on host   |
| `prod`    | `.env.prod`       | gitignored, real secrets, MySQL in compose  |
| `test`    | (none, defaults)  | tests don't need MySQL; SQLite is overridden|

## Common commands

```bash
# Install deps
uv sync

# Run dev server (host MySQL must be reachable, see .env.dev)
APP_ENV=dev uv run uvicorn src.main:app --reload

# Tests
APP_ENV=test uv run pytest

# Migrations
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head

# First-time bootstrap on a fresh DB. Three single-purpose steps:
#   1. alembic upgrade head           — schema (DDL only)
#   2. python -m scripts.init         — seed business data (RBAC for now;
#                                       site_config etc. will land here)
#   3. python -m scripts.create_superuser  — create the first super-user
uv run python -m scripts.init
ADMIN_USERNAME=admin ADMIN_PASSWORD=*** \
    uv run python -m scripts.create_superuser

# Re-sync RBAC after adding permission codes / changing ROLE_DEFINITIONS.
# Same effect as the RBAC step inside `init`, but a focused tool — what
# you reach for in production after a `Permissions` change.
uv run python -m scripts.sync_rbac

# Backend dev compose from the repository root
docker compose -f docker-compose.dev.yml up -d --build

# Full one-shot prod deploy from the repository root
cp .env.example .env
docker compose -f docker-compose.prod.yml up -d --build
```

## Adding a new permission

1. Add a class attribute to `Permissions` in `src/core/constants.py`
   (e.g. `BLOG_READ = "blog:read"`). Optionally add a friendly label
   to `PERMISSION_LABELS`.
2. Use it in routes: `Depends(require_permission(Permissions.BLOG_READ))`.
3. Deploy: `uv run python -m scripts.sync_rbac` on every env.
   The new row is INSERTed and bound to `admin` automatically (admin
   carries `"permissions": "*"` in `ROLE_DEFINITIONS`). `normal_user`
   (or any other role) bindings are a policy decision — either add
   the code to that role's entry in `ROLE_DEFINITIONS` (defaults for
   fresh deploys) or bind via the CMS (one-off for an existing env).

**Never rename a code that has shipped** — `role_permission` rows
reference codes by their string value through the `permission.id` FK.
Removals must go through an explicit alembic migration so the deletion
is reviewable.

## Adding a new default role

1. Declare the code on `Roles` in `src/core/constants.py`
   (e.g. `EDITOR = "editor"`).
2. Add a matching entry to `ROLE_DEFINITIONS` with name, description,
   and the permission codes it should hold by default.
3. Deploy: `uv run python -m scripts.sync_rbac` on every env.

`sync_rbac` is strictly additive — adding a code to an existing role's
entry will bind it on the next sync, but **removing** one will NOT
unbind it. Unbinds are a policy change; do them via the CMS or an
alembic data migration. Same rename rule as permissions: never rename
a role code that has shipped.

## What's done vs. pending

**Done:** project skeleton, `src/core/*`, ORM models for all 11 apps,
Alembic env (schema-only — RBAC defaults live in code), pytest
infrastructure with full model round-trip coverage, root Docker Compose
deployment, Nginx config, **user app (schemas/services/routes), JWT auth +
RBAC dependency, `Permissions` / `ROLE_DEFINITIONS` constants +
`sync_rbac` service + `init` / `create_superuser` bootstrap scripts**.

**Pending:** Pydantic schemas + routes for the remaining 10 apps,
comment moderation flow, friend-link review flow, image-host plugin,
Redis-backed counter cache (`blog_stat.view_count` / `like_count`).
