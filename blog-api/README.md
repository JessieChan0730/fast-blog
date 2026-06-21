# blog-api

FastBlog 后端 API 模块，负责业务接口、数据库迁移、权限初始化、定时任务与静态资源访问。

## 目录结构

```text
blog-api/
├── alembic/              # 数据库迁移脚本
├── resources/            # 敏感词等后端资源
├── scripts/              # 初始化、创建管理员等脚本
├── src/
│   ├── apps/             # 业务模块
│   ├── core/             # 配置、数据库、安全、依赖等基础能力
│   ├── api.py            # 路由注册
│   ├── main.py           # FastAPI 入口
│   └── scheduler_worker.py
├── static/               # 本地静态文件
├── tests/                # 测试用例
├── alembic.ini
├── pyproject.toml
└── README.md
```

## 环境要求

- Python >= 3.12
- uv
- MySQL 8.x
- Redis 7.x

## 本地运行

### 1. 安装依赖

```bash
cd blog-api
uv sync
```

### 2. 准备环境变量

开发环境默认读取 `.env.dev`。首次运行前确认以下配置与本地服务一致：

```env
APP_ENV=dev
DB_HOST=localhost
DB_PORT=3306
DB_USER=<your-db-user>
DB_PASSWORD=<your-db-password>
DB_NAME=blog_dev
REDIS_URL=redis://localhost:6379/0
```

如果本地没有 MySQL / Redis，可以在仓库根目录使用 Docker 启动开发依赖：

```bash
docker compose -f docker-compose.dev.yml up -d mysql redis
```

### 3. 初始化数据库

先创建数据库：

```bash
mysql -uroot -p -e "CREATE DATABASE IF NOT EXISTS blog_dev DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

执行迁移和初始化脚本：

```bash
APP_ENV=dev uv run alembic upgrade head
APP_ENV=dev uv run python -m scripts.init
APP_ENV=dev uv run python -m scripts.create_superuser
```

### 4. 启动服务

```bash
APP_ENV=dev uv run fastapi dev src/main.py
```

默认访问：

- API 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`
- API 前缀：`http://127.0.0.1:8000/api/v1`

## 测试与检查

```bash
# 单元测试
APP_ENV=test uv run pytest

# 代码检查
uv run ruff check .

# 自动格式化
uv run ruff format .
```
