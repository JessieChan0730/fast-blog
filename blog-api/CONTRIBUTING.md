# blog-api 贡献指南

本文说明 `blog-api` 的本地质量检查、Git hooks 和 CI 规则。更完整的目录结构与开发约定见
[`AGENTS.md`](./AGENTS.md) 和 [`CLAUDE.md`](./CLAUDE.md)。

## 1. 首次准备

本仓库的 Git hooks 放在仓库根目录，由后端和前端共享。`commit-msg` 是纯 shell 校验，不再依赖外部 Node 提交校验包或根级 `package.json`。

若本地 hooks 还没有安装，进入 `blog-view` 安装一次前端依赖即可完成 Husky 激活：

```bash
cd blog-view
pnpm install --frozen-lockfile
```

后端依赖由 `uv.lock` 锁定：

```bash
cd blog-api
uv sync --locked --all-groups
```

## 2. 常用检查命令

```bash
uv run ruff check .                         # lint
uv run ruff check --fix .                   # 自动修复可修复 lint
uv run ruff format --check .                # 格式检查
uv run ruff format .                        # 格式化
APP_ENV=test uv run pytest                  # 单元测试
APP_ENV=test uv run pytest --cov=src --cov-report=term-missing
```

提交前建议至少运行：

```bash
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest
```

## 3. Git hooks 与智能分发

仓库根目录的 Husky hooks 会按变更路径分发：

- `commit-msg`：全仓通用，使用 Conventional Commits 校验提交消息。
- `pre-commit`：只在暂存区包含 `blog-api/**/*.py` 时运行后端 Ruff 自动修复和格式化。
- `pre-commit`：只在暂存区包含 `blog-view/**` 时运行前端 `lint-staged`。
- `pre-push`：只在待 push 变更包含 `blog-api/**` 时运行后端 lint、format check 和测试。
- `pre-push`：只在待 push 变更包含 `blog-view/**` 时运行前端 type-check、测试和 build。

因此，只改 `blog-api` 不会触发 `blog-view` 钩子；只改 `blog-view` 也不会触发后端钩子。提交消息格式检查属于通用规则，始终执行。

不要使用 `git commit --no-verify` 或 `git push --no-verify` 绕过检查。规则误报时应修正规则或在 PR 中说明，而不是跳过门禁。

## 4. CI

`.github/workflows/blog-api-ci.yml` 只在以下情况触发：

- push 到 `main` 且变更包含 `blog-api/**`
- PR 变更包含 `blog-api/**`
- 修改 `.github/workflows/blog-api-ci.yml`

CI 使用 Python 3.12 和 `uv sync --locked --all-groups` 安装依赖，然后执行：

```bash
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest --cov=src --cov-report=term-missing
```

当前覆盖率只输出报告，不设置失败阈值。
