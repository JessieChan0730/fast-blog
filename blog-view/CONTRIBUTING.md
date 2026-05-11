# 贡献指南（blog-view）

感谢参与 `blog-view` 的开发！无论你是人类协作者还是 AI 代理，请在提交代码前阅读本文档。
更详细的目录结构、命名约定与样式规则请见 [`CLAUDE.md`](./CLAUDE.md) 与 [`AGENTS.md`](./AGENTS.md)。

---

## 1. 开发环境

| 项       | 要求                                                     |
| -------- | -------------------------------------------------------- |
| Node.js  | `>= 18.0.0`（推荐 20）                                   |
| 包管理器 | **pnpm**（仓库附带 `pnpm-lock.yaml`，不要混用 npm/yarn） |
| 操作系统 | macOS / Linux / Windows（git bash 推荐）                 |

首次克隆后：

```bash
pnpm install   # 同时会自动执行 husky 安装钩子（prepare 脚本）
```

确认 `.husky/_/` 目录已生成，说明本地 git hooks 已激活。

常用命令：

```bash
pnpm dev          # 启动开发服务器
pnpm build        # 类型检查 + 生产构建
pnpm lint         # ESLint 检查并自动修复
pnpm format       # Prettier 格式化
pnpm type-check   # 仅运行 vue-tsc
pnpm test         # vitest watch
pnpm test:run     # vitest 单次运行
pnpm check:i18n   # 中文硬编码检查
pnpm check        # 一键跑 lint + type-check + i18n + test:run
```

---

## 2. 分支与提交规范

### 2.1 分支命名

按变更类型命名，使用 kebab-case：

| 前缀         | 用途                      |
| ------------ | ------------------------- |
| `feat/*`     | 新功能                    |
| `fix/*`      | bug 修复                  |
| `refactor/*` | 重构（无行为变化）        |
| `docs/*`     | 文档变更                  |
| `chore/*`    | 构建脚本、依赖、CI 等杂项 |
| `test/*`     | 仅测试相关变更            |

示例：`feat/blog-tags-filter`、`fix/footer-overflow`。

### 2.2 提交信息（Conventional Commits）

提交信息由仓库根目录的 `commit-msg` 钩子直接校验，必须遵循 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/)：

```
<type>(<scope>): <subject>
```

| type       | 用途                                       |
| ---------- | ------------------------------------------ |
| `feat`     | 新功能                                     |
| `fix`      | bug 修复                                   |
| `refactor` | 不改变行为的重构                           |
| `perf`     | 性能优化                                   |
| `style`    | 仅格式调整（空白、分号等），不影响代码逻辑 |
| `test`     | 新增/修改测试                              |
| `docs`     | 文档变更                                   |
| `build`    | 影响构建系统或依赖的变更                   |
| `ci`       | CI 配置变更                                |
| `chore`    | 杂项（不影响 src 或 test 的变更）          |
| `revert`   | 回滚某次提交                               |

示例：

```
feat: add blog category filter
fix(blog-detail): correct toc highlight on scroll
refactor(stores): split app.store.ts by domain
chore(ci): add github actions workflow
```

如果 commit 信息不符合规范，`commit-msg` 钩子会拒绝提交。

---

## 3. 本地校验流程

代码质量分三层防御，本地两层 + CI 一层。

### 3.1 pre-commit（提交前，快速检查）

`git commit` 时触发 `lint-staged`，**只检查暂存区文件**：

| 文件类型            | 执行                                                                |
| ------------------- | ------------------------------------------------------------------- |
| `*.{ts,tsx,vue,js}` | `eslint --fix` → `prettier --write` → `node scripts/check-i18n.mjs` |
| `*.{css,json,md}`   | `prettier --write`                                                  |

失败原因常见：

- ESLint 报错（例如未使用变量、`any` 类型）
- Prettier 修改了文件，但你需要 `git add` 一下被自动修改的内容
- 检测到硬编码中文（详见 §4）

### 3.2 commit-msg（提交信息校验）

仓库根目录的 `commit-msg` 钩子直接校验提交信息格式，规则见 §2.2，不再依赖外部 Node 提交校验包。

### 3.3 pre-push（推送前，全量检查）

`git push` 时依次执行：

1. `pnpm type-check`（vue-tsc）
2. `pnpm exec vitest run --passWithNoTests`
3. `pnpm build`

通常需要 30~60 秒。如果在 push 前已经本地跑过 `pnpm check`，pre-push 应该一路绿。

### 3.4 一键本地校验

```bash
pnpm check
```

等价于 lint + type-check + i18n + test:run，**建议每次提交前手动跑一次**。

### 3.5 关于 `--no-verify`

**不要使用 `git commit --no-verify` / `git push --no-verify` 绕过钩子。**
钩子是提醒，CI 才是门禁；本地绕过钩子只会把问题推迟到 CI，浪费团队时间。
如果钩子误报，请在 PR 中讨论调整规则，而不是单方面绕过。

---

## 4. i18n 规范

### 4.1 基本规则

**所有用户可见的字符串必须通过 i18n 调用，不允许硬编码中文。**

```vue
<!-- ❌ -->
<p>加载中...</p>
<BaseButton label="确认" />

<!-- ✅ -->
<p>{{ t('common.loading') }}</p>
<BaseButton :label="t('common.confirm')" />
```

`*.json` / `*.config.{js,ts}` / 注释 中允许中文，源码中（`.vue` / `.ts` / `.tsx` / `.js`）的字符串字面量与模板文本中**不允许**。

### 4.2 新增文案的步骤

1. 在 `src/locales/zh-CN.ts` 与 `src/locales/en-US.ts` 中按"领域.字段"风格新增键值。
2. 在组件中使用 `const { t } = useTranslation()`（i18next-vue）然后 `t('key')`。
3. 提交时 `check:i18n` 会在 lint-staged 中自动校验。

### 4.3 关于 `.i18n-allowlist`

仓库根存在 `.i18n-allowlist`，列出了**历史遗留**的 7 个包含硬编码中文的文件。
新增的代码不允许添加到 allowlist；如果你正在重构 allowlist 中的某个文件，**优先**把它的字面量迁移到 locales，迁移完成后从 allowlist 中删除该行。

allowlist 是整文件豁免：列在里面的文件不会被检查；不在里面的文件一旦含中文（注释除外）即拒。

---

## 5. 代码风格

详细规则见 `CLAUDE.md`。简要约束：

- TypeScript strict 模式，禁用未使用变量/参数（前缀 `_` 跳过）
- Prettier：无分号、单引号、尾逗号、100 列、2 空格
- 路径别名 `@/` 指向 `src/`，禁止跨多层 `../../`
- Vue 组件 PascalCase；通用基础组件以 `Base` 开头
- 业务组件按 `components/<domain>/` 分类；页面按 `pages/<domain>/XxxPage.vue` 归档
- 颜色用语义 token（`bg-bg`、`text-fg`、`ring-border`），不直接写 `bg-white`
- 服务调用走 `services/*.service.ts`，禁止组件内直接 `axios`
- 状态管理用 Pinia setup 写法（`*.store.ts`），按需 `persist`

---

## 6. 测试要求

| 模块           | 测试要求                           |
| -------------- | ---------------------------------- |
| `utils/`       | **必须**有单元测试（纯函数容易测） |
| `composables/` | **必须**有单元测试                 |
| `services/`    | 推荐有测试（用 axios mock 适配器） |
| `stores/`      | 推荐有测试（涉及业务逻辑时）       |
| `components/`  | 关键交互/快照测试即可              |

- 测试运行环境：Vitest + happy-dom
- 全局 setup：`src/test/setup.ts`
- 命名：`*.test.ts` 或 `*.spec.ts`，放在被测对象同目录或 `src/test/`
- 命令：`pnpm test`（watch）/ `pnpm test:run`（一次性）/ `pnpm test:coverage`

> 当前项目还**没有任何**测试文件，CI 的 `vitest run --passWithNoTests` 会通过。
> 第一次新增业务逻辑时请同时补一份测试，逐步把项目覆盖度建起来。

---

## 7. 提交前 checklist

```
[ ] 本地已运行 pnpm check 并全部通过
[ ] 新增/修改的文案已走 i18n（zh-CN.ts + en-US.ts 同步）
[ ] 新增的业务逻辑已补充单元测试（utils/composables 强制）
[ ] 没有引入新的依赖；如必须新增，已在 PR 描述中说明理由
[ ] UI 变更已在浏览器中实际验证（亮/暗模式 + 移动端折行）
[ ] 提交信息符合 Conventional Commits
[ ] 没有使用 --no-verify
```

---

## 8. CI 与 PR 流程

### 8.1 GitHub Actions

仓库根目录的 `.github/workflows/blog-view-ci.yml` 在以下时机触发：

- push 到 `main` 分支（仅当 `blog-view/**` 有变更）
- 任何针对 `main` 的 PR（仅当 `blog-view/**` 有变更）

> 注：GitHub Actions 只识别仓库根 `.github/workflows/`，所以工作流文件必须放在
> `E:/frontwebWorkSpace/fastapi-blog/.github/workflows/`，不能放在 `blog-view/.github/`。
> 但工作流内部通过 `defaults.run.working-directory: blog-view` 和 `paths` 过滤，
> 实际只在 `blog-view/` 子目录下执行，并且只在 `blog-view/**` 有变更时触发。

CI 执行：`pnpm install --frozen-lockfile` → `lint` → `type-check` → `check:i18n` → `test:run` → `build`。

**任意步骤失败即 CI 红，PR 不允许合并。**

### 8.2 PR 描述模板（建议）

```
## 变更摘要
- ...

## 关联 Issue
Closes #xxx

## 测试方式
- [ ] 本地 pnpm check 通过
- [ ] 在浏览器中测试（说明覆盖的场景）

## 截图 / 录屏（UI 变更必填）
```

---

## 9. AI 协作约定

如果你是 AI 代理（Claude / Cursor / Copilot 等）在为此项目写代码：

1. **不允许**直接写中文文案，必须使用 i18n key。任何 UI 字符串先加到 `src/locales/{zh-CN,en-US}.ts`。
2. **新增组件必须用 TypeScript**，禁用 `any`（必要时显式 `// eslint-disable-next-line` 并说明原因）。
3. **新增业务逻辑必须补单元测试**，至少覆盖一个 happy-path 和一个 edge case。
4. **不允许绕过** ESLint / type-check / test，即不允许 `--no-verify` / `// @ts-ignore` 滥用 / `eslint-disable` 大段代码。
5. **API 类型从 `src/types/` 导入**，不允许在组件内重复声明 API 形状。
6. **不允许随意新增依赖**：能用 `@vueuse/core` 或已有工具解决的，不引入第三方库。新增依赖必须在 PR 描述中说明用途。
7. **修改完成后必须运行 `pnpm check` 并保证通过**；如果发现自己的修改破坏了既有测试，应优先修复而非删除/跳过测试。
8. **目录与命名遵守 `CLAUDE.md`**，禁止把页面文件直接堆在 `pages/` 根目录、禁止把业务组件放进 `components/common/`。

---

## 10. 反馈与协助

- 钩子误报或规则需要调整：开 Issue 或在 PR 中讨论
- `.i18n-allowlist` 中文件清理进度：按域分批 PR，每个 PR 处理一个文件并从清单中删除
- CI 配置变更：限定在 `chore(ci): xxx` 提交，单独 PR

**记住：钩子是提醒，CI 才是门禁。** 本地检查负责提高效率，CI 负责保证质量。
