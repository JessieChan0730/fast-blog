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
  FastBlog 是基于 <strong>FastAPI</strong>、<strong>Vue 3</strong>、<strong>Vite</strong>、<strong>TypeScript</strong>、<strong>MySQL</strong>、<strong>Redis</strong> 和 <strong>Docker Compose</strong> 构建的前后端分离个人博客系统。
</p>

<p align="center">
  <a href="./README.md">中文</a>
  ·
  <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="./blog-api/README.md">后端 API</a>
  ·
  <a href="./blog-view/README.md">访客前台</a>
  ·
  <a href="./blog-cms/README.md">管理后台</a>
  ·
  <a href="./deploy/DEPLOYMENT.md">部署文档</a>
</p>

## 快速开始

推荐使用仓库根目录的 `docker-compose.prod.yml` 作为生产入口，一次性启动后端 API、访客前台、管理后台、Nginx、MySQL 与 Redis。

```bash
cp .env.example .env
# 编辑 .env，至少替换 DB_PASSWORD、DB_ROOT_PASSWORD、JWT_SECRET_KEY、ADMIN_PASSWORD
docker compose -f docker-compose.prod.yml up -d --build
```

部署完成后默认访问：

- 访客前台：`http://<host>/`
- 管理后台：`http://<host>/admin/`
- API：`http://<host>/api/v1/`
- 健康检查：`http://<host>/health`

只需要启动后端开发栈时，可使用：

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

各子项目也可以独立运行：

```bash
# 后端，默认 http://127.0.0.1:8000
cd blog-api
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py

# 访客前台，默认 http://127.0.0.1:5173
cd blog-view
pnpm install
pnpm dev

# 管理后台，默认 http://127.0.0.1:5999
cd blog-cms
pnpm install
pnpm dev:tdesign
```

更完整的部署说明见 [deploy/DEPLOYMENT.md](./deploy/DEPLOYMENT.md)。

## 开发计划

### 已完成

- ~~用户登录、权限控制。~~
- ~~博客编写、更新、删除。~~
- ~~分类、标签管理。~~
- ~~评论审核、回复、删除。~~
- ~~照片墙管理。~~
- ~~友链申请、审核。~~
- ~~个人资料、站点配置。~~
- ~~媒体上传、对象存储配置。~~
- ~~访客前台浏览、暗黑模式、国际化。~~
- ~~Markdown 渲染、代码高亮。~~
- ~~Docker 一键部署。~~
- ~~基础测试、CI/CD。~~

### 下一步计划

- 照片墙多图片。
- 允许用户添加权限。
- 允许用户添加路由。

## 致谢

感谢 [vue-vben-admin](https://github.com/vbenjs/vue-vben-admin) 提供优秀的后台管理系统工程基础。FastBlog 的 `blog-cms` 管理后台基于该项目二次开发，并结合博客内容管理场景进行了定制。

## 许可协议

本项目使用 [Apache License 2.0](./LICENSE) 开源协议。
