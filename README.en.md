<p align="center">
  <img src="./img/logo.svg" width="96" height="96" alt="FastBlog logo" />
</p>

<h1 align="center">FastBlog</h1>

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Vue%203-Frontend-42b883" alt="Vue 3" />
  <img src="https://img.shields.io/badge/License-Apache--2.0-blue" alt="License" />
</p>

<p align="center">
  FastBlog is a decoupled personal blog system built with <strong>FastAPI</strong>, <strong>Vue 3</strong>, <strong>Vite</strong>, <strong>TypeScript</strong>, <strong>MySQL</strong>, <strong>Redis</strong>, and <strong>Docker Compose</strong>.
</p>

<p align="center">
  <a href="./README.md">中文</a>
  ·
  <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="./blog-api/README.md">Backend API</a>
  ·
  <a href="./blog-view/README.md">Public Frontend</a>
  ·
  <a href="./blog-cms/README.md">Admin Dashboard</a>
  ·
  <a href="./deploy/DEPLOYMENT.en.md">Deployment Guide</a>
</p>

> The Chinese [README.md](./README.md) remains the primary documentation. This file provides an English version for international readers.

## Overview

FastBlog includes:

- `blog-api`: FastAPI backend API, database migrations, initialization scripts, scheduled tasks, and static resource access.
- `blog-view`: public-facing blog frontend for visitors.
- `blog-cms`: admin dashboard for content, comments, media, friend links, site configuration, and system management.
- `deploy`: Docker, Nginx, and deployment-related configuration.

## Quick Start

For production-like deployment, use the root-level `docker-compose.prod.yml` to start the backend API, public frontend, admin dashboard, Nginx, MySQL, and Redis together.

```bash
cp .env.example .env
# Edit .env and replace at least DB_PASSWORD, DB_ROOT_PASSWORD, JWT_SECRET_KEY, and ADMIN_PASSWORD.
docker compose -f docker-compose.prod.yml up -d --build
```

Default URLs after deployment:

- Public frontend: `http://<host>/`
- Admin dashboard: `http://<host>/admin/`
- API: `http://<host>/api/v1/`
- Health check: `http://<host>/health`

To start only the backend development stack:

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

Each subproject can also run independently:

```bash
# Backend, default http://127.0.0.1:8000
cd blog-api
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py

# Public frontend, default http://127.0.0.1:5173
cd blog-view
pnpm install
pnpm dev

# Admin dashboard, default http://127.0.0.1:5999
cd blog-cms
pnpm install
pnpm dev:tdesign
```

For full deployment details, see [deploy/DEPLOYMENT.en.md](./deploy/DEPLOYMENT.en.md).

## Roadmap

### Completed

- User login and permission control.
- Blog creation, update, and deletion.
- Category and tag management.
- Comment review, reply, and deletion.
- Photo wall management.
- Friend link application and review.
- Profile and site configuration.
- Media upload and object storage configuration.
- Public frontend browsing, dark mode, and internationalization.
- Markdown rendering and code highlighting.
- One-command Docker deployment.
- Basic tests and CI/CD.

### Next

- Multiple images for the photo wall.
- Allow users to add permissions.
- Allow users to add routes.

## Acknowledgements

Thanks to [vue-vben-admin](https://github.com/vbenjs/vue-vben-admin) for providing an excellent admin system foundation. FastBlog's `blog-cms` module is customized on top of that project for blog content management scenarios.

## License

This project is licensed under the [Apache License 2.0](./LICENSE).
