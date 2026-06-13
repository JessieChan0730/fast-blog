# fastapi-blog

一个采用前后端分离架构的个人博客系统。后端基于 **FastAPI** 提供 RESTful API，访客侧前端使用 **Vue 3** 构建阅读界面，管理侧提供独立的 **FastAPI Blog CMS** 控制台。

## 架构总览

- **monorepo**：三个子项目共存于同一仓库，独立部署、独立依赖。
- **接口契约**：后端通过 OpenAPI 暴露文档（`/docs`、`/openapi.json`），前端可直接消费。
- **统一响应**：后端返回 `{ code, message, data }` envelope，前端在 `services/request.ts` 中统一解包。
- **部署**：仓库根目录提供 Docker Compose 一键部署，统一启动 blog-api、blog-view、blog-cms、Nginx、MySQL、Redis。

## 技术栈

### 后端 (blog-api)

- **Python 3.12** · **FastAPI** · **SQLAlchemy 2.0 (async)** · **MySQL 8.4**
- **Alembic** 数据迁移 · **uv** 依赖管理
- **passlib + bcrypt** 密码哈希 · **python-jose** JWT
- **pytest + pytest-asyncio + httpx** 测试（SQLite in-memory）
- **Gunicorn + Uvicorn Worker** 生产运行 · **Nginx** 反向代理 · **Docker Compose** 一键部署

### 前端 (blog-view)

- **Vue 3.5** + `<script setup>` + Composition API
- **Vite 5** + **TypeScript** (strict)
- **Tailwind CSS 3** + 设计 token（CSS 变量，支持暗黑模式）
- **Pinia** + `pinia-plugin-persistedstate` 状态管理
- **Vue Router 4** (History 模式)
- **Axios** 统一封装的 HTTP 客户端
- **i18next + i18next-vue** 国际化（中 / 英）
- **marked + DOMPurify** 安全的 Markdown 渲染
- **Vitest + happy-dom + @vue/test-utils** 单元测试
- **ESLint + Prettier + Husky + lint-staged** 代码质量
- **unplugin-auto-import** + **unplugin-vue-components** 自动注册

### 管理后台 (blog-cms)

- **Vue 3** + **Vite** + **TypeScript**
- **TDesign Vue Next** 后台组件
- **Pinia** + **Vue Router**
- **Vben Admin** workspace 基础包
- **pnpm workspace + Turbo** monorepo 工程化

## 仓库目录

```
fastapi-blog/
├── docker-compose.dev.yml       # 后端开发环境编排：API + MySQL + Redis
├── docker-compose.prod.yml      # 生产一键部署编排：前台 + 后台 + API + 基础组件
├── deploy/                      # Docker / Nginx 部署文件
│   ├── api/                     # 后端镜像 Dockerfile 与容器启动脚本
│   ├── nginx/                   # 一体化 Nginx 配置
│   └── web/                     # 前台 / 后台静态资源镜像 Dockerfile
│
├── blog-api/                   # 后端服务：FastAPI 提供 RESTful API
│   ├── src/
│   │   ├── main.py             # FastAPI 入口
│   │   ├── api.py              # 集中注册各业务路由
│   │   ├── core/               # config / database / security / mixins / deps
│   │   └── apps/               # 按业务领域拆分：user / tag / profile / category /
│   │                           # blog / comment / photo / friend_link /
│   │                           # site_config / media / operation_log
│   ├── alembic/                # 数据迁移脚本
│   ├── scripts/                # 一次性脚本：init（RBAC）、create_superuser 等
│   ├── tests/                  # pytest 测试
│   ├── resources/              # 敏感词等后端资源
│   └── static/                 # 本地静态文件 / 上传目录
│
├── blog-view/                  # 访客阅读前端：Vue 3 + Vite + Tailwind
│   └── src/
│       ├── pages/              # 路由页面，按领域分目录
│       │   ├── readme/         # 关于页 / 个人简介
│       │   ├── blog/           # 博客列表 + 详情
│       │   ├── photo/          # 照片墙
│       │   ├── friend-link/    # 友链
│       │   └── error/          # 404 等错误页
│       ├── components/         # 组件库：common / layout / blog / photo / friend-link
│       ├── services/           # 接口封装，按领域分文件 (*.service.ts)
│       ├── stores/             # Pinia stores (*.store.ts)
│       ├── composables/        # 可复用的组合式函数 (use*.ts)
│       ├── router/             # 路由配置
│       ├── locales/            # i18n 语言包 (zh-CN / en-US)
│       ├── types/              # 全局 TS 类型
│       └── utils/              # 纯函数工具
│
└── blog-cms/                   # 管理后台前端：FastAPI Blog CMS
    └── apps/web-tdesign/       # CMS 应用入口：Vue 3 + Vite + TDesign
```

> 各子项目内的开发约定与目录细则分别见：
> - 后端：[`blog-api/CLAUDE.md`](./blog-api/CLAUDE.md)、[`blog-api/README.md`](./blog-api/README.md)
> - 前端：[`blog-view/CLAUDE.md`](./blog-view/CLAUDE.md)
> - 管理后台：[`blog-cms/CLAUDE.md`](./blog-cms/CLAUDE.md)、[`blog-cms/README.md`](./blog-cms/README.md)

## 当前进度

### blog-api (后端)

已完成：

- 项目脚手架：FastAPI 入口、配置加载、async 数据库连接、JWT/RBAC 基础设施
- 核心业务模型与 schema：用户、标签、分类、博客、评论、照片、友链、个人资料、站点配置、媒体、操作日志
- Alembic 迁移脚本与初始化脚本（`scripts.init` 同步 RBAC、`scripts.create_superuser` 创建超管）
- 评论敏感词过滤词库支持（`base.txt` / `custom.txt` / `whitelist.txt`）
- 测试环境：SQLite in-memory + pytest-asyncio，覆盖 ORM 模型增删查与关联关系
- 生产部署：根目录 Docker Compose、`deploy/api` / `deploy/web` 镜像构建、Nginx 反向代理配置

### blog-view (访客前端)

已完成：

- 基础工程化：Vite、TypeScript strict、Tailwind + 设计 token、暗黑模式
- 路由骨架：首页 (Readme)、博客列表 / 详情、照片墙、友链、404 错误页
- 通用组件库雏形：`components/common`、`components/layout`
- 状态管理与服务层：Pinia stores、按领域拆分的 `services/*.service.ts`
- 国际化（中 / 英）切换与持久化
- Markdown 渲染管线：marked + 代码高亮 + DOMPurify 安全过滤
- 测试基础设施：Vitest + happy-dom
- CI/CD：GitHub Actions 工作流 + Husky pre-commit / commit-msg 钩子

### blog-cms (管理后台)

已完成 `1.0.0-rc.1` 候选版：

- 基础工程化：Vben Admin monorepo、Vue 3、Vite、TypeScript、TDesign Vue Next
- 登录、刷新 token、动态 CMS 菜单、RBAC 权限控制
- 内容管理：文章、分类、标签、评论列表 / 审核 / 回复 / 删除
- 媒体与站点：照片墙、友链审核、主理人资料、站点配置、对象存储配置
- 系统与运维：用户、角色、权限、通知、Redis 缓存、定时任务、日志、分析页
- 生产构建：静态资源构建到 `apps/web-tdesign/dist`，默认通过 `/api` 对接后端

## 后续规划

### 后端

- 完善业务路由的鉴权与权限校验，对接 RBAC
- 富文本 / Markdown 文章的全文检索（计划接入 Meilisearch 或类似方案）
- 媒体 / 图床上传接口（本地存储 + 对接第三方对象存储）
- 操作日志的查询与审计接口
- 邮件 / WebHook 通知（评论提醒、友链申请等）
- API 限流与缓存层

### 访客前端

- 博客详情页 TOC、阅读进度、代码块复制、图片预览等增强交互
- 评论组件（含敏感词反馈与登录态）
- 全站搜索 UI（对接后端检索接口）
- SEO：预渲染 / SSR 选型与落地
- 移动端适配与无障碍细化
- 性能优化：路由级懒加载、图片懒加载与占位

## 生产一键部署

推荐使用仓库根目录的 `docker-compose.prod.yml` 作为生产入口：

```bash
cp .env.example .env
# 编辑 .env，至少替换 DB_PASSWORD、DB_ROOT_PASSWORD、JWT_SECRET_KEY、ADMIN_PASSWORD
docker compose -f docker-compose.prod.yml up -d --build
```

部署后默认访问：

- 访客前台：`http://<host>/`
- 管理后台：`http://<host>/admin/`
- API：`http://<host>/api/v1/`
- 健康检查：`http://<host>/health`

根 compose 会通过 `deploy/api/Dockerfile` 构建后端镜像，并在同一个 Nginx 镜像中构建和托管 `blog-view` 与 `blog-cms`。`init` 容器会在 MySQL、Redis 健康后自动执行 `alembic upgrade head`、`python -m scripts.init`、`python -m scripts.create_superuser`；这些初始化步骤按幂等方式设计，可在重复部署时再次执行。

`.env.example` 中以 `__REPLACE_ME` 或 `__GENERATE_WITH_` 开头的占位值必须替换，否则自动初始化会直接失败。Docker 相关入口已集中到仓库根目录和 `deploy/` 下，`blog-api` 只保留后端源码、迁移和业务初始化脚本。

只需要启动后端开发栈时，可使用：

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

## 快速开始

各子项目独立运行，详见对应目录下的 README：

```bash
# 启动后端（默认 http://127.0.0.1:8000）
cd blog-api
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py

# 启动访客前端（默认 http://127.0.0.1:5173）
cd blog-view
pnpm install
pnpm dev

# 启动管理后台（默认 http://127.0.0.1:5999）
cd blog-cms
pnpm install
pnpm dev:tdesign
```

## 许可协议

本项目仅用于个人学习与博客自部署，暂未指定开源协议。

## 代码质量与智能分发

仓库根目录统一维护 Husky hooks 和 Conventional Commits 校验。`commit-msg` 对全仓生效；`pre-commit`、`pre-push` 会按路径智能分发：`blog-api/**` 只运行后端 Ruff/pytest 检查，`blog-view/**` 只运行前端 lint/type-check/test/build 检查。

后端 CI 位于 `.github/workflows/blog-api-ci.yml`，仅在 `blog-api/**` 或该 workflow 自身变更时触发；前端 CI 位于 `.github/workflows/blog-view-ci.yml`，仅在 `blog-view/**` 或该 workflow 自身变更时触发。统一贡献流程见 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。
