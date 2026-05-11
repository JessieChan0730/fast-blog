# 贡献指南

本文是 `fastapi-blog` 仓库级贡献指南，适用于仓库内所有子项目。各子项目可以有自己的
`AGENTS.md`、`CLAUDE.md` 或 README 说明目录与编码细节，但提交、hooks、CI 门禁以本文和
仓库根目录的 `.husky/`、`.github/workflows/` 为准。

## 基本原则

- 按实际变更范围运行本地检查；同时修改多个子项目时，必须分别通过对应检查。
- PR 合并前必须等待对应 GitHub Actions CI 全部通过；任意一步失败都不能合并。
- 不要使用 `git commit --no-verify` 或 `git push --no-verify` 绕过 hooks。
- CI 是最终门禁，hooks 是本地提前发现问题的辅助检查。

## 分支与提交信息

分支建议按变更类型命名，使用 kebab-case：

| 前缀         | 用途                      |
| ------------ | ------------------------- |
| `feat/*`     | 新功能                    |
| `fix/*`      | bug 修复                  |
| `refactor/*` | 重构（无行为变化）        |
| `docs/*`     | 文档变更                  |
| `chore/*`    | 构建脚本、依赖、CI 等杂项 |
| `test/*`     | 仅测试相关变更            |

仓库根目录的 `.husky/commit-msg` 会校验提交信息，格式为：

```text
<type>(optional-scope): <description>
```

允许的 `type`：

```text
feat, fix, chore, docs, style, refactor, perf, test, build, ci, revert
```

要求：

- 描述必须以小写字母或数字开头。
- scope 可选，可包含字母、数字、`.`、`_`、`/`、`-`。
- `fixup!`、`squash!`、Merge commit 和标准 Revert commit 会被 hook 放行。

示例：

```text
feat(blog-view): add category filter
fix(blog-api): validate comment payload
docs: move contributing guide to repo root
chore(ci): update frontend workflow
```

## 仓库级 hooks

Husky hooks 位于仓库根目录 `.husky/`，会按变更路径分发：

| Hook         | 触发条件                 | 执行内容                                        |
| ------------ | ------------------------ | ----------------------------------------------- |
| `commit-msg` | 所有提交                 | 校验 Conventional Commits                       |
| `pre-commit` | 暂存区包含 `blog-view/`  | 在 `blog-view` 执行 `pnpm exec lint-staged`     |
| `pre-commit` | 暂存区包含 `blog-api/*.py` | 对暂存 Python 文件执行 Ruff fix 与 format       |
| `pre-push`   | 待推送变更包含 `blog-view/` | 执行前端 type-check、unit tests、build          |
| `pre-push`   | 待推送变更包含 `blog-api/`  | 执行后端 Ruff lint、format check、pytest        |

如果本地 hooks 尚未安装，进入 `blog-view` 安装一次依赖会通过 `prepare` 脚本激活 Husky：

```bash
cd blog-view
pnpm install --frozen-lockfile
```

## blog-api

`blog-api` 是 FastAPI 后端项目，依赖由 `uv.lock` 锁定。

### 环境

| 项       | 要求                  |
| -------- | --------------------- |
| Python   | `>= 3.12`             |
| 包管理器 | `uv`                  |
| 测试环境 | `APP_ENV=test`        |

首次准备：

```bash
cd blog-api
uv sync --locked --all-groups
```

### 本地检查

常用命令：

```bash
uv run ruff check .
uv run ruff check --fix .
uv run ruff format --check .
uv run ruff format .
APP_ENV=test uv run pytest
APP_ENV=test uv run pytest --cov=src --cov-report=term-missing
```

提交前至少运行：

```bash
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest
```

### hooks 行为

`pre-commit` 只处理暂存区内的 `blog-api/**/*.py`：

1. `uv run ruff check --fix <staged-python-files>`
2. `uv run ruff format <staged-python-files>`
3. 自动重新 `git add` 被 Ruff 修改的文件

`pre-push` 在待推送变更包含 `blog-api/` 时运行：

```bash
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest
```

### CI

`.github/workflows/blog-api-ci.yml` 在以下情况触发：

- push 到 `main` 且变更包含 `blog-api/**`
- PR 变更包含 `blog-api/**`
- 修改 `.github/workflows/blog-api-ci.yml`

CI 使用 Python 3.12，执行：

```bash
uv sync --locked --all-groups
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest --cov=src --cov-report=term-missing
```

后端 PR 必须等待 `blog-api CI` 通过后才能合并。

## blog-view

`blog-view` 是 Vue 3 + Vite 访客端前端项目，依赖由 `pnpm-lock.yaml` 锁定。

### 环境

| 项       | 要求                                                     |
| -------- | -------------------------------------------------------- |
| Node.js  | `>= 18.0.0`，推荐 20                                    |
| 包管理器 | `pnpm`，不要混用 npm/yarn                               |
| 测试环境 | Vitest + happy-dom                                      |

首次准备：

```bash
cd blog-view
pnpm install --frozen-lockfile
```

### 本地检查

常用命令：

```bash
pnpm dev
pnpm lint
pnpm type-check
pnpm check:i18n
pnpm test:run
pnpm build
pnpm check
```

`pnpm check` 等价于：

```bash
pnpm lint
pnpm type-check
pnpm check:i18n
pnpm test:run
```

提交前建议运行 `pnpm check`；涉及构建、路由、环境变量或打包行为时，再额外运行
`pnpm build`。

### hooks 行为

`pre-commit` 在暂存区包含 `blog-view/` 时运行 `pnpm exec lint-staged`。

`lint-staged` 当前规则：

| 文件类型            | 执行                                                                |
| ------------------- | ------------------------------------------------------------------- |
| `*.{ts,tsx,vue,js}` | `eslint --fix` -> `prettier --write` -> `node scripts/check-i18n.mjs` |
| `*.{css,json,md}`   | `prettier --write`                                                  |

`pre-push` 在待推送变更包含 `blog-view/` 时运行：

```bash
pnpm run type-check
pnpm exec vitest run --passWithNoTests
pnpm run build
```

### CI

`.github/workflows/blog-view-ci.yml` 在以下情况触发：

- push 到 `main` 且变更包含 `blog-view/**`
- PR 变更包含 `blog-view/**`
- 修改 `.github/workflows/blog-view-ci.yml`

CI 使用 Node 20、pnpm 9，执行：

```bash
pnpm install --frozen-lockfile
pnpm lint
pnpm type-check
pnpm check:i18n
pnpm test:run
pnpm build
```

前端 PR 必须等待 `blog-view CI` 通过后才能合并。

### 额外要求

- 所有用户可见文案必须通过 i18n，不允许在 `.vue`、`.ts`、`.tsx`、`.js` 源码中硬编码中文。
- 新增或修改文案时，同步维护 `src/locales/zh-CN.ts` 与 `src/locales/en-US.ts`。
- `utils/` 和 `composables/` 新增逻辑必须补单元测试。
- UI 变更需要在浏览器中验证亮色、暗色和移动端折行。
- 不要随意新增依赖；确需新增时，在 PR 描述中说明用途和替代方案。

## blog-cms

`blog-cms` 当前仍处于规划阶段，目录内尚未启用实际工程、hooks 和 CI。

在 `blog-cms` 开始正式开发前，第一批工程化 PR 必须同时补齐：

- 子项目依赖锁文件和常用脚本
- `.husky/pre-commit` 中针对 `blog-cms/` 的本地检查分发
- `.husky/pre-push` 中针对 `blog-cms/` 的推送前检查
- `.github/workflows/blog-cms-ci.yml`
- 本文档中的 `blog-cms` 检查命令和 CI 流程

在对应 CI 建好前，不应合并 `blog-cms` 的正式业务代码。

## 跨子项目变更

同时修改多个子项目时，按变更范围组合执行检查：

```bash
cd blog-api
uv run ruff check .
uv run ruff format --check .
APP_ENV=test uv run pytest

cd ../blog-view
pnpm check
pnpm build
```

PR 中需要说明影响的子项目，并等待所有被触发的 CI 通过。只修改仓库根目录文档时，可能不会触发
子项目 CI；如果文档变更同步调整了 hooks 或 workflows，则必须确认对应 workflow 运行通过。

## PR checklist

```text
[ ] 提交信息符合 Conventional Commits
[ ] 已运行受影响子项目的本地检查
[ ] 已等待受影响子项目的 GitHub Actions CI 通过
[ ] 没有使用 --no-verify 绕过 hooks
[ ] 新增依赖已在 PR 描述中说明
[ ] 前端用户可见文案已接入 i18n
[ ] 新增业务逻辑已补充必要测试
[ ] UI 变更已提供截图或录屏
```
