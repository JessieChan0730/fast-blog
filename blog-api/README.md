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

## 数据库迁移

### 新人拉到代码后（首次跑）

只需一条命令：

```bash
uv run alembic upgrade head
```

这会把 `alembic/versions/` 下所有还没应用的迁移按顺序跑到你本地库里。前提是你已经做完了"快速开始"前两步（装好依赖、建好空库）。

> ⚠️ **不要**跑 `alembic revision --autogenerate`！迁移文件已经 commit 在仓库里，新人直接复用就行。autogenerate 是改 model 的人才用的。

### 改了 model 后（协作流程）

```bash
# 改 models.py 的人 ↓
uv run alembic revision --autogenerate -m "describe what changed"
# 打开 alembic/versions/<新文件>.py 检查 upgrade()/downgrade() 是否合理
git add alembic/versions/<新文件>.py src/apps/.../models.py
git commit -m "feat: add xxx"
git push

# 其他人 pull 之后 ↓
git pull
uv run alembic upgrade head      # 把新迁移应用到自己的库
```

只要养成「改 model → 立刻生成迁移 → 一起 commit」的习惯，团队所有人的库结构就永远跟代码同步。

### `revision` 和 `upgrade` 的区别

| 命令 | 谁用 | 做什么 |
| --- | --- | --- |
| `alembic revision --autogenerate -m "..."` | 改 model 的人 | 对比"模型代码 vs 当前库"，**生成**一个新的迁移文件到 `alembic/versions/` |
| `alembic upgrade head` | 每个开发者 | **执行** `alembic/versions/` 里所有还没跑过的迁移 |
| `alembic downgrade -1` | 改坏了想撤回的人 | 回滚最新一版迁移 |
| `alembic current` | 排查问题时 | 查看当前库停在哪个版本 |
| `alembic history` | 排查问题时 | 列出所有迁移版本和顺序 |

### 常见坑

- **autogenerate 不是 100% 可靠**。它能识别加表/加列/加索引，但**重命名列**会被识别成「删掉旧列 + 加个新列」（数据会丢）。这种情况要手改迁移文件，用 `op.alter_column(...)` 改名字。
- **生成的迁移文件必须看一眼再 commit**，特别留意有没有意外的 `op.drop_table()`。
- **`alembic_version` 表别手动删**。它记录当前库停在哪个迁移版本，删了之后 alembic 会以为库是空的，再 `upgrade head` 就会报"表已存在"。

## 权限与 RBAC

User app 提供 `User`、`Role`、`Permission` 三张资源表 + `user_role`、`role_permission` 两张关联。

### 权限码约定

权限码统一走 `资源:动作` 风格（`user:read`、`blog:create`），存在 `permission` 表里，但**真源在代码里**：`src/core/constants.py::Permissions`。

```python
class Permissions:
    USER_READ   = "user:read"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    ROLE_READ, ROLE_CREATE, ROLE_UPDATE, ROLE_DELETE = ...
    PERMISSION_READ, PERMISSION_CREATE, PERMISSION_UPDATE, PERMISSION_DELETE = ...
```

### 内置角色

`src/core/constants.py` 里的 `ROLE_DEFINITIONS` 声明了两个内置角色，由
`scripts.sync_rbac` 在每次部署时幂等同步到 DB：

| 角色 | 权限 |
| --- | --- |
| `admin` | 全部权限（`"permissions": "*"`，加了新权限码自动跟进） |
| `normal_user` | 仅 `user:read`（其他按业务策略再绑） |

alembic 不参与 RBAC 数据，只管 schema；想改默认角色或权限，改常量后跑
`sync_rbac` 即可，不需要新写 data migration。

`User.is_super=True` 也能直接绕过权限校验，但只留给 bootstrap 出来的那个账号，日常账号都走角色。

### 在路由里加守卫

```python
from typing import Annotated
from fastapi import Depends
from src.apps.user.models import User
from src.core.constants import Permissions
from src.core.deps import require_permission

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    current_user: Annotated[User, Depends(require_permission(Permissions.USER_DELETE))],
):
    ...
```

`require_permission(code)` 内部依次：

1. 调 `get_current_user` 解析 Bearer token、查用户、剔除 disabled / 软删的账号
2. `current_user.is_super=True` 直接通过
3. 否则比对用户的 `roles → permissions → code`，没命中就 403

### 加新权限的标准流程（重要）

权限列表会随业务增长，工作流是：

**1. 在常量里加一行**（`src/core/constants.py`）：

```python
class Permissions:
    ...
    BLOG_READ   = "blog:read"
    BLOG_CREATE = "blog:create"

PERMISSION_LABELS = {
    ...
    Permissions.BLOG_READ:   "查看博客",   # 可选，UI 上显示用
    Permissions.BLOG_CREATE: "新增博客",
}
```

**2. 在路由里直接用**：

```python
@router.get("/blogs")
async def list_blogs(
    _: Annotated[User, Depends(require_permission(Permissions.BLOG_READ))],
):
    ...
```

**3. 部署时同步到 DB**：

```bash
uv run python -m scripts.sync_rbac
# + inserted 2 permission(s): blog:read, blog:create
# = no new roles to insert
# + added 2 role-permission binding(s)
#     admin -> blog:read
#     admin -> blog:create
```

`sync_rbac` 的行为：

- 把 `Permissions` 里有、DB 里没有的权限码 INSERT 进去
- 把 `ROLE_DEFINITIONS` 里有、DB 里没有的角色 INSERT 进去
- 按 `ROLE_DEFINITIONS` 里每个角色声明的权限码补齐缺失的绑定
  （`admin` 写的是 `"*"`，永远代表「当前 DB 里全部权限」）
- `name` 默认取 `PERMISSION_LABELS[code]`，没有就用 code 本身（CMS 里能改）
- **永不删除**任何 row 或 binding——删除属于策略变更，必须走显式迁移
- `scripts/create_superuser.py` 内部已经先调一次 `sync_rbac`，所以首次部署一条命令搞定

#### 三条铁律

- **已发布的 code 不要改值**。常量名可以改，但字符串值不能改——DB 里的 `permission.code` 列存的就是这个字符串，路由代码也按它判断。
- **删除走迁移**，不走 sync。哪个角色失去哪些权限需要人盯着审。
- **非 admin 角色的默认绑定**（比如给 `normal_user` 加 `blog:read`）改
  `ROLE_DEFINITIONS` 里那一项，下次 `sync_rbac` 就生效。运行时调整某
  个具体角色的权限走 CMS。`sync_rbac` 不会因为你从 `ROLE_DEFINITIONS`
  里删掉一个 code 就去解绑——解绑必须走显式迁移。

### 登录与 token

```
POST /api/v1/auth/login          OAuth2 表单（Swagger 的 Authorize 按钮直接能用）
POST /api/v1/auth/login/json     JSON body（CMS 前端用）
POST /api/v1/auth/refresh        refresh_token 换新 access_token
GET  /api/v1/auth/me             当前用户
POST /api/v1/auth/me/password    自助改密码
```

access token 的 `sub` 是 user id，HS256 用 `JWT_SECRET_KEY` 签名——上生产前**务必**改 `.env.prod` 里的密钥。

### 部署小抄

| 场景 | 命令 |
| --- | --- |
| 全新环境首次部署 | `alembic upgrade head` → `python -m scripts.init` → `ADMIN_PASSWORD=*** python -m scripts.create_superuser` |
| 加了新权限码 / 新默认角色 | `uv run python -m scripts.sync_rbac` |
| 忘了 admin 密码 | `ADMIN_PASSWORD=*** uv run python -m scripts.create_superuser --force` |

## Docker 一键起开发库

只想用 Docker 跑数据库、应用本机起，最简单的做法：

```bash
docker compose up -d mysql
```

`docker-compose.yml` 里的 MySQL 映射到本机 3306，账号密码与 `.env.dev` 已经对齐。

## 生产部署（Docker 全量）

```bash
# 1. 准备生产配置
cp .env.prod.example .env.prod
vim .env.prod        # 填真密码、JWT_SECRET_KEY 等

# 2. 一键拉起 api + mysql + nginx
docker compose -f docker-compose.prod.yml up -d --build

# 3. 进容器跑迁移（首次部署）
docker compose -f docker-compose.prod.yml exec api uv run alembic upgrade head
```

部署后 Nginx 监听 80 端口：
- `http://<server>/` → 转发到 FastAPI
- `http://<server>/static/` → 直接读静态文件

## 环境配置说明

`APP_ENV` 决定加载哪份 `.env` 文件：

| `APP_ENV` | 读取文件 | 用途 |
| --- | --- | --- |
| `dev` | `.env.dev` | 本地开发，已 commit 默认值 |
| `prod` | `.env.prod` | 生产环境，**不要 commit** |
| `test` | （无，用 Settings 默认值） | 跑测试，DB 不会真连上 |

所有可配置项在 `.env.example` 里都有注释。

## 当前进度

**已完成**：项目脚手架、`src/core/*`、11 张业务表的 ORM 模型、Alembic 异步迁移、pytest 基础设施 + 模型冒烟测试、Dockerfile、开发/生产 docker-compose、Nginx 配置、**user app（schemas + services + routes）、JWT 登录/刷新、RBAC 权限依赖（`require_permission`）、RBAC source-of-truth（`Permissions` / `ROLE_DEFINITIONS` 常量）+ `sync_rbac` + `create_superuser` 启动脚本**。

**待完成**：剩余 10 个 app 的 schemas + 路由、评论审核、友链审核、图床插件、Redis 缓存层。

## 相关文档

- [`CLAUDE.md`](./CLAUDE.md) - 详细目录约定、设计取舍、字段含义、踩坑记录
- [`.env.example`](./.env.example) - 全部环境变量及注释
