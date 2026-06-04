# FastAPI Blog CMS

FastAPI Blog CMS 是 `fastapi-blog` 的管理后台前端，用于内容、媒体、站点配置、权限和运维数据管理。当前版本为 `1.0.0-rc.1`，适合作为正式 1.0 前的候选版本验证。

## 功能范围

- 内容管理：文章、分类、标签、评论列表、评论审核、管理员回复、评论删除
- 媒体与站点：照片墙、友情链接审核、主理人资料、站点配置、图片存储配置
- 系统管理：用户、角色、权限、动态 CMS 菜单、站内通知
- 运维工具：Redis 缓存、定时任务、操作日志、异常日志、访问日志、登录日志
- 数据看板：文章、评论、访问量和写作热力图概览

## 技术栈

- Vue 3 + Vite + TypeScript
- TDesign Vue Next
- Pinia + Vue Router
- Vben Admin workspace 基础包
- pnpm workspace + Turbo

## 环境要求

- Node.js `^20.19.0 || ^22.18.0 || ^24.0.0`
- pnpm `>=10.0.0`
- 已启动并初始化的 `blog-api`

## 后端前置步骤

CMS 菜单、权限、站点资料和站点配置依赖后端初始化数据。首次运行前，在仓库的 `blog-api` 目录执行：

```bash
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
APP_ENV=dev uv run fastapi dev src/main.py
```

既有环境升级后，请在 `blog-api` 目录执行 `APP_ENV=dev uv run python -m scripts.sync_rbac` 同步新增权限，并在角色管理中按需分配 `comment:update`。

开发环境中 CMS 会把 `/api` 代理到 `http://localhost:8000/api/v1`，并把 `/static` 代理到后端静态资源服务。

## 本地开发

```bash
pnpm install
pnpm dev:tdesign
```

默认访问地址为 `http://localhost:5999`。

也可以只运行应用包：

```bash
pnpm -F @fastapi-blog/cms-web run dev
```

## 构建与预览

```bash
pnpm -F @fastapi-blog/cms-web run typecheck
pnpm -F @fastapi-blog/cms-web run build
pnpm -F @fastapi-blog/cms-web run preview
```

生产构建默认读取 `apps/web-tdesign/.env.production`：

- `VITE_GLOB_API_URL=/api`
- `VITE_ROUTER_HISTORY=hash`
- `VITE_ARCHIVER=true`

构建产物位于 `apps/web-tdesign/dist`，并会生成 `apps/web-tdesign/dist.zip`。

## 部署约定

生产环境建议由 Nginx 或部署网关托管 CMS 静态资源，并将 `/api` 反向代理到 `blog-api` 的 `/api/v1`，将 `/static` 指向后端静态资源目录或对象存储访问域名。

如果 API 与 CMS 不在同一域名下，可以在部署时覆盖 `VITE_GLOB_API_URL`，但不要保留模板 mock 地址。

## 版本状态

`1.0.0-rc.1` 已具备管理后台主要运营流程，但正式 1.0 前仍建议完成以下收尾：

- 前端全量单测配置修复：`happy-dom` 脚本加载测试和 `.vue` 测试插件配置
- 使用满足 `engines.node` 的 Node.js 版本执行发布构建

## 许可协议

本项目使用仓库根目录的 Apache-2.0 License。Vben Admin 基础包仍遵循其原项目许可。
