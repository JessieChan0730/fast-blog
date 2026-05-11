# blog-api

博客后端服务，基于 FastAPI + SQLAlchemy + MySQL。本文档面向「拿到代码就能跑起来」的最短路径，更深入的目录约定与设计取舍见 [`CLAUDE.md`](./CLAUDE.md)。

## 技术栈

- **Python 3.12** · **FastAPI** · **SQLAlchemy 2.0 (async)** · **MySQL 8.4**
- **Alembic** 数据迁移
- **uv** 依赖管理
- **passlib + bcrypt** 密码哈希 · **python-jose** JWT
- **pytest + pytest-asyncio + httpx** 测试（SQLite in-memory）
- **Gunicorn + Uvicorn Worker** 生产运行 · **Nginx** 反向代理 · **Docker Compose** 一键部署

## 目录速览

```
blog-api/
├── pyproject.toml          # uv 依赖 + pytest/ruff 配置
├── alembic/                # 迁移脚本
├── src/
│   ├── main.py             # FastAPI 入口
│   ├── api.py              # 集中注册各 app 的 router
│   ├── registry.py         # 汇总所有 ORM 模型供 Alembic 发现
│   ├── core/               # config / database / security / mixins / deps
│   └── apps/               # 每个业务一个目录：models.py / schemas.py / routes.py
│       ├── user/  tag/  profile/  category/  blog/  comment/
│       ├── photo/  friend_link/  site_config/  media/  operation_log/
└── tests/                  # conftest + 模型冒烟测试
```

完整目录树与每张表的设计说明详见 [`CLAUDE.md`](./CLAUDE.md)。

## 环境要求

- Python ≥ 3.12
- [uv](https://docs.astral.sh/uv/) ≥ 0.5
- MySQL 8.x（本地或 Docker，二选一）

## 快速开始（开发环境）

### 1. 安装依赖

```bash
cd blog-api
uv sync
```

### 2. 准备配置文件

`.env.dev` 已经带好开发默认值（数据库名 `blog_dev`、用户 `blog`、密码 `blogpass`）。如果你的本地 MySQL 用的是别的账号，直接改这个文件即可：

```bash
# blog-api/.env.dev
DB_HOST=localhost
DB_PORT=3306
DB_USER=blog
DB_PASSWORD=blogpass
DB_NAME=blog_dev
```

敏感词词库不随仓库提交。需要启用评论内容过滤时，在本地准备词库目录，并在 `.env.dev` 里配置路径：

```bash
cp -r resources/sensitive_words.example resources/sensitive_words.local
```

```bash
# blog-api/.env.dev
SENSITIVE_WORDS_DIR=resources/sensitive_words.local
```

词库目录下支持三个文件：`base.txt`、`custom.txt`、`whitelist.txt`。每行一个词，空行和 `#` 开头的注释会被忽略；`whitelist.txt` 用来移除误伤词。

> 想完全用 Docker 跑 MySQL，跳到下面「Docker 一键起开发库」一节。

### 3. 建库 + 跑迁移

```bash
# 在 MySQL 里手动建一次空库
mysql -uroot -p -e "CREATE DATABASE blog_dev DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

# 应用仓库里已 commit 的迁移（schema only —— RBAC 数据在下一步灌）
APP_ENV=dev uv run alembic upgrade head
```

> ⚠️ 不要跑 `alembic revision --autogenerate` —— 迁移文件已经 commit 在仓库里，
> 直接 `upgrade head` 应用就行。生成迁移是「改了 model 的人」的工作，详见下面
> [「数据库迁移」](#数据库迁移)。

### 4. 初始化业务数据

```bash
APP_ENV=dev uv run python -m scripts.init
# ==> initializing RBAC
# + inserted 12 permission(s): user:read, ...
# + inserted 2 role(s): admin, normal_user
# + added 13 role-permission binding(s)
```

目前 `init` 只做 RBAC 同步：把 `Permissions` / `ROLE_DEFINITIONS` 常量
（`src/core/constants.py`）灌到 DB。脚本幂等，重跑是 no-op。后续会扩展
承载站点配置（版权信息、图床配置等）。

### 5. 创建首个超级用户

```bash
APP_ENV=dev ADMIN_USERNAME=admin ADMIN_PASSWORD=adminpass \
    uv run python -m scripts.create_superuser
# + created super user id=1 username='admin'
```

脚本只创建账号，不做 RBAC 初始化（那是上一步 `init` 的事）。已存在的同名
用户会被跳过；想强制重置密码 + 重绑 admin 角色，加 `--force`。

### 6. 启动开发服务器

二选一：

```bash
# 方式 A：fastapi-cli（带热重载、好看的启动信息）
APP_ENV=dev uv run fastapi dev src/main.py

# 方式 B：直接 uvicorn
APP_ENV=dev uv run uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

> ⚠️ 在 `blog-api/` 根目录执行，不要进到 `src/` 里再跑。

## 访问入口

服务起来后，浏览器或 curl 打开：

| 路径 | 用途 |
| --- | --- |
| `http://127.0.0.1:8000/docs` | Swagger UI（交互式 API 文档） |
| `http://127.0.0.1:8000/redoc` | ReDoc（只读 API 文档） |
| `http://127.0.0.1:8000/openapi.json` | OpenAPI Schema（前端可直接拉来生成 SDK） |
| `http://127.0.0.1:8000/health` | 健康检查（返回 `{"status":"ok","env":"dev"}`） |
| `http://127.0.0.1:8000/api/v1/...` | 业务接口前缀（具体路由开发中陆续加） |

## 跑测试

```bash
APP_ENV=test uv run pytest
```

测试用 SQLite in-memory，不依赖 MySQL，速度快。覆盖了所有 ORM 模型的增删查与关联关系。