# 生产部署流程

语言： [中文](./DEPLOYMENT.md) | [English](./DEPLOYMENT.en.md)

本文档说明如何用仓库根目录的 Docker Compose 一键部署完整博客系统：

- `blog-view`：访客前台，访问 `/`
- `blog-cms`：管理后台，访问 `/admin/`
- `blog-api`：FastAPI 后端，访问 `/api/v1/`
- 基础组件：Nginx、MySQL、Redis、定时任务 worker

生产部署入口统一在仓库根目录：

- `docker-compose.prod.yml`
- `.env`
- `deploy/api/`
- `deploy/web/`
- `deploy/nginx/`

## 1. 服务器准备

建议使用一台 Linux 服务器。至少准备：

- Docker Engine
- Docker Compose v2 插件，也就是 `docker compose` 命令
- Git
- 可用的 80 端口，或在 `.env` 中修改 `WEB_HTTP_PORT`
- 服务器防火墙 / 云安全组放行 HTTP 端口

检查命令：

```bash
docker --version
docker compose version
git --version
```

如果 80 端口已被占用，需要先停止占用进程，或后续把 `WEB_HTTP_PORT=80` 改成其他端口，例如 `WEB_HTTP_PORT=8080`。

## 2. 获取代码

```bash
git clone <your-repo-url> fastapi-blog
cd fastapi-blog
```

如果是直接上传代码包，也要确保当前目录是项目根目录，并且能看到：

```text
docker-compose.prod.yml
.env.example
deploy/
blog-api/
blog-view/
blog-cms/
```

## 3. 填写生产环境配置

从模板生成生产配置：

```bash
cp .env.example .env
```

Windows PowerShell 可用：

```powershell
Copy-Item .env.example .env
```

生产部署只需要填写根目录 `.env`。不要把 `.env` 提交到 Git。

### 必填项

这些值必须替换，自动初始化脚本会拒绝 `__REPLACE_ME` 或 `__GENERATE_WITH_` 开头的占位值：

```dotenv
DB_PASSWORD=__REPLACE_ME__
DB_ROOT_PASSWORD=__REPLACE_ME_ROOT__
JWT_SECRET_KEY=__GENERATE_WITH_openssl_rand_-hex_32__
ADMIN_PASSWORD=__REPLACE_ME_ADMIN_PASSWORD__
```

建议修改为：

```dotenv
DB_PASSWORD=<生成一个强密码>
DB_ROOT_PASSWORD=<生成一个更强的 root 密码>
JWT_SECRET_KEY=<生成一个 32 字节以上随机密钥>
ADMIN_USERNAME=admin
ADMIN_PASSWORD=<后台管理员初始密码>
ADMIN_EMAIL=<可选，管理员邮箱>
```

生成随机密钥示例：

```bash
openssl rand -hex 32
```

如果服务器没有 `openssl`，也可以在有 Python 的环境执行：

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 端口和访问域名

默认 Nginx 暴露 80 端口：

```dotenv
WEB_HTTP_PORT=80
```

如果使用域名，例如 `https://blog.example.com`，当前 compose 仍只负责 HTTP。HTTPS 建议由外层 Nginx、Caddy、宝塔、云负载均衡或 CDN 处理。

同源部署下前端和 API 都走同一个域名，一般不需要额外 CORS 配置。保留或按域名修改即可：

```dotenv
CORS_ORIGINS=["http://localhost"]
```

如果 API 会被其他域名直接访问，改成实际来源：

```dotenv
CORS_ORIGINS=["https://blog.example.com","https://admin.example.com"]
```

### 数据库和 Redis

Compose 内部会启动 MySQL 和 Redis。保持服务名即可：

```dotenv
DB_HOST=mysql
DB_PORT=3306
DB_USER=blog
DB_NAME=blog
REDIS_URL=redis://redis:6379/0
```

不要在生产 compose 中把 `DB_HOST` 或 `REDIS_URL` 改成 `localhost`，因为容器内的 `localhost` 指向容器自己。

### 邮件配置

如果要启用密码找回通知，填写 SMTP：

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

如果暂时不用邮件，可以先留空；相关接口会按后端逻辑处理。

### 静态文件和对象存储

默认使用本地静态文件卷：

```dotenv
STATIC_DIR=static
STATIC_URL=/static
STORAGE_TYPE=local
```

如果后续在 CMS 中配置 OSS/COS，建议提前设置：

```dotenv
SITE_CONFIG_SECRET_KEY=<生成一个随机密钥>
```

使用阿里云 OSS 时填写：

```dotenv
STORAGE_TYPE=aliyun
ALIYUN_OSS_ACCESS_KEY_ID=
ALIYUN_OSS_ACCESS_KEY_SECRET=
ALIYUN_OSS_BUCKET=
ALIYUN_OSS_ENDPOINT=
ALIYUN_OSS_DOMAIN=
```

使用腾讯云 COS 时填写：

```dotenv
STORAGE_TYPE=cos
TENCENT_COS_SECRET_ID=
TENCENT_COS_SECRET_KEY=
TENCENT_COS_REGION=
TENCENT_COS_BUCKET=
TENCENT_COS_DOMAIN=
```

### 首次站点资料

这些字段会被 `python -m scripts.init` 用于首次初始化个人资料。可以先留空，后续在 CMS 中维护：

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

如果想首次部署就有资料，可提前填写。`PROFILE_TAGS` 使用英文逗号分隔，例如：

```dotenv
PROFILE_TAGS=Python,FastAPI,Vue,Docker
```

## 4. 前端生产环境文件

正常同源部署不需要改前端环境文件，当前默认配置已经匹配根 compose：

- `blog-view/.env.production`
  - `VITE_API_BASE_URL=/api/v1`
- `blog-cms/apps/web-tdesign/.env.production`
  - `VITE_BASE=/admin/`
  - `VITE_GLOB_API_URL=/api/v1`

只有在你修改了后端 `APP_PREFIX`、后台访问路径 `/admin/`，或不再使用同源 Nginx 代理时，才需要同步调整这些文件。

## 5. 启动前配置检查

在项目根目录执行：

```bash
docker compose -f docker-compose.prod.yml --env-file .env config
```

如果输出完整配置，说明 compose 文件和环境变量能被解析。

如果提示变量为空或占位符未替换，回到 `.env` 修正后再执行。

## 6. 首次部署

构建并启动完整生产栈：

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

Compose 会启动这些服务：

- `mysql`
- `redis`
- `init`
- `api`
- `scheduler`
- `web`

其中 `init` 是一次性初始化容器，会在 MySQL 和 Redis 健康后执行：

```bash
alembic upgrade head
python -m scripts.init
python -m scripts.create_superuser
```

`api` 和 `scheduler` 会等待 `init` 成功完成后再启动。

## 7. 部署后验证

查看服务状态：

```bash
docker compose -f docker-compose.prod.yml ps
```

查看初始化日志：

```bash
docker compose -f docker-compose.prod.yml logs init
```

查看运行日志：

```bash
docker compose -f docker-compose.prod.yml logs -f api web scheduler
```

访问验证：

- 前台：`http://<服务器IP或域名>/`
- 后台：`http://<服务器IP或域名>/admin/`
- API 健康检查：`http://<服务器IP或域名>/health`
- API 文档：`http://<服务器IP或域名>/docs`

后台登录：

- 用户名：`.env` 中的 `ADMIN_USERNAME`
- 密码：`.env` 中的 `ADMIN_PASSWORD`

## 8. 日常更新

拉取新代码：

```bash
git pull
```

重新构建并启动：

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

更新时会再次运行 `init`。迁移、RBAC、CMS 菜单、站点默认配置和超管创建脚本按幂等方式设计，可重复执行。

## 9. 常用运维命令

暂停服务，不删除容器：

```bash
docker compose -f docker-compose.prod.yml stop
```

停止并删除容器、网络，但保留数据卷：

```bash
docker compose -f docker-compose.prod.yml down
```

停止并删除数据卷，慎用，会删除 MySQL、Redis、静态文件卷：

```bash
docker compose -f docker-compose.prod.yml down -v
```

重启 API：

```bash
docker compose -f docker-compose.prod.yml restart api
```

查看容器资源：

```bash
docker stats
```

## 10. 数据备份

MySQL 数据在 Docker named volume `fastapi-blog_mysql_data` 中。建议定期导出 SQL：

```bash
docker compose -f docker-compose.prod.yml exec mysql sh -c \
  'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" "$MYSQL_DATABASE"' > backup.sql
```

静态上传文件在 named volume `fastapi-blog_static_data` 中。可按服务器备份策略备份 Docker volume，或临时运行容器导出：

```bash
docker run --rm \
  -v fastapi-blog_static_data:/data:ro \
  -v "$PWD":/backup \
  alpine tar czf /backup/static_data.tar.gz -C /data .
```

恢复前请先停止服务，并确认目标环境没有重要新数据。

## 11. 常见问题

### init 容器失败

先看日志：

```bash
docker compose -f docker-compose.prod.yml logs init
```

常见原因：

- `.env` 里 `DB_PASSWORD`、`DB_ROOT_PASSWORD`、`JWT_SECRET_KEY`、`ADMIN_PASSWORD` 仍是占位符。
- MySQL 初始化失败或密码不一致。
- 数据库卷已有旧数据，但 `.env` 改了 MySQL 用户或密码。

### API 不健康

查看日志：

```bash
docker compose -f docker-compose.prod.yml logs api
```

确认：

- `DB_HOST=mysql`
- `REDIS_URL=redis://redis:6379/0`
- `APP_PREFIX=/api/v1`
- `mysql` 和 `redis` 都是 healthy

### 前台能打开但接口失败

确认 Nginx 反代路径：

- 后端前缀是 `.env` 中的 `APP_PREFIX=/api/v1`
- 前台生产环境是 `blog-view/.env.production` 的 `VITE_API_BASE_URL=/api/v1`
- 后台生产环境是 `blog-cms/apps/web-tdesign/.env.production` 的 `VITE_GLOB_API_URL=/api/v1`

如果改了其中一个，其他地方必须同步。

### 后台刷新后 404

后台部署在 `/admin/`，Nginx 已配置 fallback 到 `/admin/index.html`。确认没有修改：

- `blog-cms/apps/web-tdesign/.env.production` 中的 `VITE_BASE=/admin/`
- `deploy/nginx/default.conf` 中的 `/admin/` location

### 端口被占用

修改 `.env`：

```dotenv
WEB_HTTP_PORT=8080
```

然后重新启动：

```bash
docker compose -f docker-compose.prod.yml up -d
```

访问地址变为 `http://<服务器IP或域名>:8080/`。

## 12. 本地后端开发栈

如果只想启动后端开发依赖和 API 容器，可使用：

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

开发 compose 使用：

- `blog-api/.env.dev`
- MySQL 容器：`blog-mysql-dev`
- Redis 容器：`blog-redis-dev`
- API 端口：`8000`

如果只在本机直接运行后端，也可以进入 `blog-api` 后执行：

```bash
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py
```
