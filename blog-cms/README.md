# blog-cms

FastBlog 管理后台模块，负责文章、分类、标签、评论、照片墙、友链、站点配置、权限与系统运维管理。

## 目录结构

```text
blog-cms/
├── apps/
│   └── web-tdesign/
│       ├── src/
│       │   ├── api/          # 后台接口封装
│       │   ├── assets/       # 静态资源
│       │   ├── components/   # 业务组件
│       │   ├── layouts/      # 布局
│       │   ├── locales/      # 国际化文案
│       │   ├── router/       # 路由配置
│       │   ├── store/        # 状态管理
│       │   ├── styles/       # 样式
│       │   ├── views/        # 页面
│       │   ├── app.vue
│       │   └── main.ts
│       └── package.json
├── internal/              # Vben 内部工程配置
├── packages/              # Vben 基础包
├── scripts/               # 工程脚本
├── package.json
├── pnpm-workspace.yaml
├── turbo.json
└── README.md
```

## 环境要求

- Node.js ^20.19.0 || ^22.18.0 || ^24.0.0
- pnpm >= 10.0.0
- 已启动并完成初始化的 `blog-api`

## 本地运行

### 1. 初始化后端

首次运行 CMS 前，先在 `blog-api` 中完成数据库迁移、权限初始化和管理员创建：

```bash
cd ../blog-api
uv sync
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py
```

### 2. 安装依赖

打开新的终端：

```bash
cd blog-cms
pnpm install
```

### 3. 准备环境变量

开发环境默认读取 `apps/web-tdesign/.env.development`：

```env
VITE_PORT=5999
VITE_GLOB_API_URL=/api
VITE_NITRO_MOCK=false
```

开发服务器会把 `/api` 代理到后端接口，把 `/static` 代理到后端静态资源服务。

### 4. 启动服务

```bash
pnpm dev:tdesign
```

默认访问：

```text
http://localhost:5999
```

## 测试与检查

```bash
# CMS 单元测试
pnpm test:tdesign

# CMS 类型检查
pnpm -F @fastapi-blog/cms-web run typecheck

# CMS lint + typecheck + i18n 检查
pnpm check:tdesign

# 生产构建验证
pnpm build:tdesign
```
