# Production Deployment Guide

Language: [Chinese](./DEPLOYMENT.md) | [English](./DEPLOYMENT.en.md)

This document explains how to deploy the complete blog system with the root-level Docker Compose setup:

- `blog-view`: public frontend, served at `/`
- `blog-cms`: admin dashboard, served at `/admin/`
- `blog-api`: FastAPI backend, served at `/api/v1/`
- Infrastructure: Nginx, MySQL, Redis, and the scheduled task worker

Production deployment is managed from the repository root:

- `docker-compose.prod.yml`
- `.env`
- `deploy/api/`
- `deploy/web/`
- `deploy/nginx/`

## 1. Server Preparation

A Linux server is recommended. Prepare at least:

- Docker Engine
- Docker Compose v2 plugin, provided by the `docker compose` command
- Git
- An available port 80, or change `WEB_HTTP_PORT` in `.env`
- Firewall or cloud security group rules that allow the HTTP port

Check the installed tools:

```bash
docker --version
docker compose version
git --version
```

If port 80 is already in use, stop the process using it first, or later change `WEB_HTTP_PORT=80` to another port, for example `WEB_HTTP_PORT=8080`.

## 2. Get the Code

```bash
git clone <your-repo-url> fastapi-blog
cd fastapi-blog
```

If you upload a source archive directly, make sure the current directory is the project root and contains:

```text
docker-compose.prod.yml
.env.example
deploy/
blog-api/
blog-view/
blog-cms/
```

## 3. Configure the Production Environment

Create the production configuration from the template:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

For production deployment, only the root `.env` file needs to be configured. Do not commit `.env` to Git.

### Required Values

These values must be replaced. The automatic initialization scripts will reject placeholders that start with `__REPLACE_ME` or `__GENERATE_WITH_`:

```dotenv
DB_PASSWORD=__REPLACE_ME__
DB_ROOT_PASSWORD=__REPLACE_ME_ROOT__
JWT_SECRET_KEY=__GENERATE_WITH_openssl_rand_-hex_32__
ADMIN_PASSWORD=__REPLACE_ME_ADMIN_PASSWORD__
```

Recommended values:

```dotenv
DB_PASSWORD=<generate-a-strong-password>
DB_ROOT_PASSWORD=<generate-a-stronger-root-password>
JWT_SECRET_KEY=<generate-a-random-key-of-at-least-32-bytes>
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<initial-admin-password>
ADMIN_EMAIL=<optional-admin-email>
```

Generate a random secret:

```bash
openssl rand -hex 32
```

If `openssl` is not available, run this in an environment with Python:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Port and Domain

By default, Nginx exposes port 80:

```dotenv
WEB_HTTP_PORT=80
```

If you use a domain such as `https://blog.example.com`, the current Compose setup still only handles HTTP. HTTPS is recommended to be handled by an outer Nginx, Caddy, aaPanel, cloud load balancer, or CDN.

For same-origin deployment, the frontend and API use the same domain, so extra CORS configuration is usually not required. You can keep the default value or change it to your domain:

```dotenv
CORS_ORIGINS=["http://localhost"]
```

If the API will be accessed directly from other domains, configure the actual origins:

```dotenv
CORS_ORIGINS=["https://blog.example.com","https://admin.example.com"]
```

### Database and Redis

Compose starts MySQL and Redis internally. Keep the service names:

```dotenv
DB_HOST=mysql
DB_PORT=3306
DB_USER=blog
DB_NAME=blog
REDIS_URL=redis://redis:6379/0
```

Do not change `DB_HOST` or `REDIS_URL` to `localhost` in production Compose. Inside a container, `localhost` points to the container itself.

### Email Configuration

To enable password recovery notifications, configure SMTP:

```dotenv
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_FROM=no-reply@example.com
MAIL_FROM_NAME=Blog
MAIL_SERVER=
MAIL_PORT=587
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
MAIL_TIMEOUT=30
```

If you do not need email for now, you can leave these fields empty. Related APIs will follow the backend logic.

### Static Files and Object Storage

By default, local static file storage is used:

```dotenv
STATIC_DIR=static
STATIC_URL=/static
STORAGE_TYPE=local
```

If you plan to configure OSS or COS in the CMS later, it is recommended to set this in advance:

```dotenv
SITE_CONFIG_SECRET_KEY=<generate-a-random-secret>
```

For Alibaba Cloud OSS:

```dotenv
STORAGE_TYPE=aliyun
ALIYUN_OSS_ACCESS_KEY_ID=
ALIYUN_OSS_ACCESS_KEY_SECRET=
ALIYUN_OSS_BUCKET=
ALIYUN_OSS_ENDPOINT=
ALIYUN_OSS_DOMAIN=
```

For Tencent Cloud COS:

```dotenv
STORAGE_TYPE=cos
TENCENT_COS_SECRET_ID=
TENCENT_COS_SECRET_KEY=
TENCENT_COS_REGION=
TENCENT_COS_BUCKET=
TENCENT_COS_DOMAIN=
```

### Initial Site Profile

These fields are used by `python -m scripts.init` to initialize the first profile. You can leave them empty and manage the profile later in the CMS:

```dotenv
PROFILE_NICKNAME=
PROFILE_AVATAR=
PROFILE_SIGNATURE=
PROFILE_BIO=
PROFILE_LOCATION=
PROFILE_MBTI=
PROFILE_JOB=
PROFILE_TAGS=
CONTACT_TWITTER=
CONTACT_INSTAGRAM=
CONTACT_STEAM=
CONTACT_GITHUB=
```

If you want the first deployment to include profile data, fill these fields before deployment. `PROFILE_TAGS` uses comma-separated values, for example:

```dotenv
PROFILE_TAGS=Python,FastAPI,Vue,Docker
```

## 4. Frontend Production Environment Files

For normal same-origin deployment, frontend environment files do not need to be changed. The current defaults already match the root Compose setup:

- `blog-view/.env.production`
  - `VITE_API_BASE_URL=/api/v1`
- `blog-cms/apps/web-tdesign/.env.production`
  - `VITE_BASE=/admin/`
  - `VITE_GLOB_API_URL=/api/v1`

Only update these files if you change the backend `APP_PREFIX`, the admin access path `/admin/`, or stop using the same-origin Nginx proxy.

## 5. Validate the Configuration Before Starting

Run this from the project root:

```bash
docker compose -f docker-compose.prod.yml --env-file .env config
```

If a complete configuration is printed, the Compose file and environment variables can be parsed.

If the command reports empty variables or unreplaced placeholders, fix `.env` and run it again.

## 6. First Deployment

Build and start the complete production stack:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Compose starts these services:

- `mysql`
- `redis`
- `init`
- `api`
- `scheduler`
- `web`

The `init` service is a one-off initialization container. After MySQL and Redis become healthy, it runs:

```bash
alembic upgrade head
python -m scripts.init
python -m scripts.create_superuser
```

The `api` and `scheduler` services wait for `init` to complete successfully before starting.

## 7. Verify the Deployment

Check service status:

```bash
docker compose -f docker-compose.prod.yml ps
```

Check initialization logs:

```bash
docker compose -f docker-compose.prod.yml logs init
```

Check runtime logs:

```bash
docker compose -f docker-compose.prod.yml logs -f api web scheduler
```

Verify access:

- Public frontend: `http://<server-ip-or-domain>/`
- Admin dashboard: `http://<server-ip-or-domain>/admin/`
- API health check: `http://<server-ip-or-domain>/health`
- API docs: `http://<server-ip-or-domain>/docs`

Admin login:

- Username: `ADMIN_USERNAME` from `.env`
- Password: `ADMIN_PASSWORD` from `.env`

## 8. Routine Updates

Pull the latest code:

```bash
git pull
```

Rebuild and restart:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

The `init` service runs again during updates. Migrations, RBAC, CMS menus, default site configuration, and super admin creation are designed to be idempotent and can be executed repeatedly.

## 9. Common Operations

Stop services without removing containers:

```bash
docker compose -f docker-compose.prod.yml stop
```

Stop and remove containers and networks while keeping data volumes:

```bash
docker compose -f docker-compose.prod.yml down
```

Stop and remove data volumes. Use with caution, because this deletes MySQL, Redis, and static file volumes:

```bash
docker compose -f docker-compose.prod.yml down -v
```

Restart the API:

```bash
docker compose -f docker-compose.prod.yml restart api
```

View container resource usage:

```bash
docker stats
```

## 10. Data Backup

MySQL data is stored in the Docker named volume `fastapi-blog_mysql_data`. It is recommended to export SQL regularly:

```bash
docker compose -f docker-compose.prod.yml exec mysql sh -c \
  'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' > backup.sql
```

Static uploads are stored in the named volume `fastapi-blog_static_data`. You can back up the Docker volume according to your server backup strategy, or export it with a temporary container:

```bash
docker run --rm \
  -v fastapi-blog_static_data:/data:ro \
  -v "$PWD":/backup \
  alpine tar czf /backup/static_data.tar.gz -C /data .
```

Before restoring, stop the services and confirm that the target environment does not contain important new data.

## 11. FAQ

### The init Container Fails

Check the logs first:

```bash
docker compose -f docker-compose.prod.yml logs init
```

Common causes:

- `DB_PASSWORD`, `DB_ROOT_PASSWORD`, `JWT_SECRET_KEY`, or `ADMIN_PASSWORD` in `.env` is still a placeholder.
- MySQL initialization failed or passwords are inconsistent.
- The database volume already contains old data, but the MySQL user or password was changed in `.env`.

### The API Is Unhealthy

Check the logs:

```bash
docker compose -f docker-compose.prod.yml logs api
```

Confirm:

- `DB_HOST=mysql`
- `REDIS_URL=redis://redis:6379/0`
- `APP_PREFIX=/api/v1`
- Both `mysql` and `redis` are healthy

### The Public Frontend Opens but API Requests Fail

Confirm the Nginx proxy paths:

- Backend prefix is `APP_PREFIX=/api/v1` in `.env`
- Public frontend production config uses `VITE_API_BASE_URL=/api/v1` in `blog-view/.env.production`
- Admin production config uses `VITE_GLOB_API_URL=/api/v1` in `blog-cms/apps/web-tdesign/.env.production`

If one of these values changes, the others must be updated accordingly.

### The Admin Dashboard Returns 404 After Refresh

The admin dashboard is deployed under `/admin/`, and Nginx is configured to fall back to `/admin/index.html`. Confirm that these files were not changed:

- `VITE_BASE=/admin/` in `blog-cms/apps/web-tdesign/.env.production`
- The `/admin/` location in `deploy/nginx/default.conf`

### Port Is Already in Use

Change `.env`:

```dotenv
WEB_HTTP_PORT=8080
```

Then restart:

```bash
docker compose -f docker-compose.prod.yml up -d
```

The access URL becomes `http://<server-ip-or-domain>:8080/`.

## 12. Local Backend Development Stack

If you only want to start backend development dependencies and the API container, run:

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

The development Compose setup uses:

- `blog-api/.env.dev`
- MySQL container: `blog-mysql-dev`
- Redis container: `blog-redis-dev`
- API port: `8000`

If you want to run only the backend directly on your machine, enter `blog-api` and run:

```bash
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py
```
