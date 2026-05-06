# CLAUDE.md — `blog-view` 前端工程化指南

> 本文件描述 `blog-view`（Vue 3 + Vite + TypeScript + Tailwind）目录结构、命名约定与工程化范式。
> Claude / 协作者在新增、修改或重构代码时，请严格遵循以下规则。

---

## 1. 技术栈

| 类别        | 选型                                                    |
| ----------- | ------------------------------------------------------- |
| 框架        | Vue 3.5 + `<script setup>` + Composition API           |
| 构建        | Vite 5                                                   |
| 语言        | TypeScript（strict 模式）                                |
| 样式        | Tailwind CSS 3 + 设计 token（CSS 变量）                  |
| 状态管理    | Pinia + pinia-plugin-persistedstate                     |
| 路由        | Vue Router 4（History 模式）                             |
| HTTP        | Axios（统一封装于 `services/request.ts`）                |
| 国际化      | i18next + i18next-vue                                   |
| Markdown    | marked + marked-highlight + DOMPurify                   |
| 工具集      | `@vueuse/core`、dayjs                                   |
| 测试        | Vitest + happy-dom + @vue/test-utils                    |
| 代码质量    | ESLint + Prettier                                       |
| 自动注册    | unplugin-auto-import + unplugin-vue-components          |

---

## 2. 目录结构

```
blog-view/
├─ public/                      # 不经构建处理的静态资源（favicon、robots.txt 等）
│  └─ favicon.svg
│
├─ src/
│  ├─ assets/                   # 经 Vite 处理的静态资源
│  │  ├─ images/                # 图片
│  │  ├─ icons/                 # SVG 图标
│  │  └─ styles/                # 全局样式
│  │     ├─ index.css           # 入口（汇总 import）
│  │     ├─ tailwind.css        # @tailwind 指令 + @layer 自定义
│  │     └─ variables.css       # 设计 token (CSS 变量)
│  │
│  ├─ components/               # 组件库
│  │  ├─ common/                # 通用基础组件 (BaseButton, BaseModal, BaseTag...)
│  │  ├─ layout/                # 应用骨架 (AppHeader, AppFooter, SearchModal...)
│  │  ├─ blog/                  # 博客业务组件
│  │  ├─ photo/                 # 照片墙业务组件
│  │  └─ friend-link/           # 友链业务组件
│  │
│  ├─ pages/                    # 路由页面，按领域二级目录归类，命名 *Page.vue
│  │  ├─ readme/
│  │  │  └─ ReadmePage.vue
│  │  ├─ blog/
│  │  │  ├─ BlogListPage.vue
│  │  │  └─ BlogDetailPage.vue
│  │  ├─ photo/
│  │  │  └─ PhotoWallPage.vue
│  │  ├─ friend-link/
│  │  │  └─ FriendLinkPage.vue
│  │  └─ error/
│  │     └─ NotFoundPage.vue
│  │
│  ├─ router/
│  │  ├─ index.ts               # createRouter / scrollBehavior / 守卫
│  │  └─ routes.ts              # 静态路由表
│  │
│  ├─ services/                 # 后端接口封装（按领域分文件）
│  │  ├─ request.ts             # axios 实例 + 拦截器 + envelope 解包
│  │  ├─ blog.service.ts
│  │  ├─ category.service.ts
│  │  ├─ comment.service.ts
│  │  ├─ photo.service.ts
│  │  ├─ friendLink.service.ts
│  │  └─ search.service.ts
│  │
│  ├─ stores/                   # Pinia stores，命名 *.store.ts
│  │  ├─ app.store.ts
│  │  ├─ blog.store.ts
│  │  └─ theme.store.ts
│  │
│  ├─ composables/              # 可复用的 Composition API 函数 (use*.ts)
│  │  ├─ useDarkMode.ts
│  │  ├─ usePagination.ts
│  │  ├─ useSearch.ts
│  │  ├─ useModal.ts
│  │  └─ useToc.ts
│  │
│  ├─ types/                    # 全局类型定义
│  │  ├─ api.ts                 # ApiResponse / PaginatedData
│  │  ├─ blog.ts
│  │  ├─ comment.ts
│  │  ├─ photo.ts
│  │  ├─ friendLink.ts
│  │  ├─ auto-imports.d.ts      # 自动生成（unplugin）
│  │  └─ components.d.ts        # 自动生成（unplugin）
│  │
│  ├─ utils/                    # 纯函数工具，无 Vue / DOM 依赖
│  │  ├─ date.ts
│  │  ├─ storage.ts
│  │  ├─ markdown.ts
│  │  └─ validate.ts
│  │
│  ├─ locales/                  # i18n
│  │  ├─ index.ts               # setupI18n
│  │  ├─ zh-CN.ts
│  │  └─ en-US.ts
│  │
│  ├─ test/                     # 测试 setup
│  │  └─ setup.ts
│  │
│  ├─ App.vue
│  ├─ main.ts                   # 应用入口（pinia / router / i18n）
│  └─ env.d.ts                  # 环境变量类型
│
├─ .env.development
├─ .env.production
├─ index.html
├─ vite.config.ts
├─ tailwind.config.ts
├─ postcss.config.js
├─ tsconfig.json
├─ tsconfig.node.json
├─ eslint.config.js
├─ .prettierrc.json
└─ package.json
```

> 任何新增文件应放入上述对应目录；不允许在 `src/` 根下散落业务文件。

---

## 3. 命名约定

| 对象             | 规则                             | 示例                          |
| ---------------- | -------------------------------- | ----------------------------- |
| Vue 组件         | PascalCase + `.vue`              | `BlogCard.vue`                |
| 路由页面         | PascalCase + `Page.vue`，置于领域子目录 | `pages/blog/BlogDetailPage.vue` |
| 通用基础组件     | `Base` 前缀                      | `BaseButton.vue`              |
| Composable       | `use` 前缀 + camelCase           | `usePagination.ts`            |
| Pinia store 文件 | `*.store.ts`，store id 与文件同名 | `app.store.ts` / `'app'`      |
| 服务文件         | `*.service.ts`                   | `blog.service.ts`             |
| 类型文件         | camelCase                        | `friendLink.ts`               |
| CSS 变量         | `--kebab-case`                   | `--bg-elevated`               |
| 环境变量         | `VITE_` 前缀 + 大写              | `VITE_API_BASE_URL`           |

---

## 4. 路径别名

`@` 等于 `src/`（在 `vite.config.ts` 与 `tsconfig.json` 中配置）。
**始终使用别名**，禁止跨多层 `../../` 相对导入。

```ts
// ✅
import BaseButton from '@/components/common/BaseButton.vue'
// ❌
import BaseButton from '../../components/common/BaseButton.vue'
```

---

## 5. 组件分层规则

1. **`components/common/`**（通用基础组件）
   - 不依赖 store / service / 路由。
   - 通过 `props + emit` 通信，必要时使用 `slot`。
   - 命名以 `Base` 开头。

2. **`components/layout/`**（应用骨架）
   - 依赖全局 store / 路由，定义页面外壳。
   - 仅在 `App.vue` 与极个别布局场景下使用。

3. **`components/<domain>/`**（业务组件）
   - 一个领域一个目录（`blog/`、`photo/`、`friend-link/`）。
   - 可调用 `services/` 与对应 store；不直接与其他领域耦合。

4. **`pages/`**
   - **必须按领域分二级目录**（`readme/`、`blog/`、`photo/`、`friend-link/`、`error/`...）。
     不允许在 `pages/` 根目录下直接堆放 `*.vue` 文件。
   - 二级目录名使用 **kebab-case**，与 `components/<domain>/` 保持一致（`friend-link`、`photo`、`blog` 等）。
   - 同一领域内允许多页面共存（例如 `blog/BlogListPage.vue` + `blog/BlogDetailPage.vue`）。
   - 该领域专属、不会跨领域复用的私有组件可放在 `pages/<domain>/components/`，
     **跨页面复用的组件仍必须放在 `src/components/<domain>/`**。
   - 页面只做"组合 + 数据编排"，不写复杂 UI 细节。
   - 任何在多页面复用的片段都应抽到 `components/` 中。
   - 路由 `import('@/pages/<domain>/XxxPage.vue')` 必须与文件实际路径一致。

---

## 6. 状态管理（Pinia）

- **每个 store 写在独立文件**：`xxx.store.ts`，导出 `useXxxStore`。
- 优先使用 setup 形式：`defineStore('id', () => { ... })`。
- 持久化通过 `pinia-plugin-persistedstate` 显式声明，不要默认全部持久化。
- store 只放"应用级 / 跨页面共享"状态；页面局部状态用 `ref` / `reactive`。
- **禁止在 store 中直接调用 axios**——通过 `services/` 间接调用，便于 mock 与替换。

---

## 7. 服务层（services）

- 所有后端调用走 `services/request.ts`：
  - 统一 baseURL、超时、错误处理。
  - 自动解包 `{ code, message, data }` envelope，`code !== 0` 抛出错误。
- 一个领域一个 `*.service.ts`，导出聚合对象（如 `blogService.list / detail`）。
- 服务函数返回 `Promise<T>`，**不返回 `AxiosResponse`**——便于上层组合。
- 失败处理在调用方 `try/catch`；底层只做日志。

---

## 8. 样式与主题

- 使用 **Tailwind 原子类**为主，必要时在 `@layer components` 中抽组合（如 `card-surface`、`island-surface`）。
- **颜色一律使用语义 token**：`bg-bg`、`text-fg`、`ring-border`，不要直接写 `bg-white` / `text-zinc-900`。
- 暗黑模式：`darkMode: 'class'`，由 `theme.store.ts` 切换 `<html>` 的 `dark` class，CSS 变量自动切换。
- 圆角 / 阴影 / 模糊统一通过 `tailwind.config.ts` 的 token 表达。
- **避免 scoped style**——除非组件内有 transition/keyframe 等无法用 utility 表达的 CSS。

---

## 9. 国际化

- 入口：`src/locales/index.ts` 的 `setupI18n(app)`。
- 语言包：`zh-CN.ts` / `en-US.ts`，键采用 `领域.字段` 风格（`nav.blog`, `readme.location`）。
- 所有用户可见字符串走 `t('xxx.yyy')`，**禁止硬编码中文/英文**。
- 切换语言：`setLocale('en-US')`，自动持久化到 `localStorage`。

---

## 10. 路由

- 静态路由集中在 `router/routes.ts`。
- 页面采用懒加载：`component: () => import('@/pages/XxxPage.vue')`。
- `meta` 字段：
  - `titleKey`：i18n 标题键
  - `tab`：高亮的导航 tab（如 `'readme'` / `'blog'`）
- 滚动行为统一在 `router/index.ts` 中处理。

---

## 11. 类型与代码风格

- TS strict、`noUnusedLocals`、`noUnusedParameters` 全开。
- 公共类型集中放在 `src/types/`，组件内部局部接口用 `interface Props {}` 即可。
- API 返回类型必须先在 `types/` 中定义，再用于 service。
- 提交前运行：`npm run type-check && npm run lint && npm run format`。

---

## 12. 测试

- 测试文件与被测对象同目录或同名 + `.spec.ts`：`useSearch.spec.ts`。
- 公共测试 setup 写在 `src/test/setup.ts`，由 `vite.config.ts` 的 `vitest.setupFiles` 引入。
- 优先测：`utils/`、`composables/`、`services/`；UI 组件做关键交互/快照即可。

---

## 13. 自动导入

- `unplugin-auto-import`：`vue` / `vue-router` / `pinia` / `@vueuse/core` 的 API 自动可用，无需手写 `import { ref } from 'vue'`。
- `unplugin-vue-components`：`src/components/**/*.vue` 自动按需注册（生成 `types/components.d.ts`）。
- 仍**显式 import** 的情况：业务组件之间、common 组件，便于 IDE 跳转和 review。

---

## 14. 环境变量

| 变量                  | 说明                              |
| --------------------- | --------------------------------- |
| `VITE_APP_TITLE`      | 浏览器标题前缀                     |
| `VITE_API_BASE_URL`   | 后端基础地址（开发可走 vite proxy）|
| `VITE_PORT`           | 本地开发端口                       |
| `VITE_USE_MOCK`       | 是否启用 mock 数据                 |

新增变量须在 `src/env.d.ts` 中声明类型，且写入 `.env.development` / `.env.production` 默认值。

---

## 15. 提交与协作

- 分支：`feat/*`、`fix/*`、`refactor/*`、`docs/*`、`chore/*`。
- 提交信息：Conventional Commits（`feat: add readme page`）。
- 在新增页面/接口前先确认 `routes.ts` / `services/` 中是否已存在。
- 修改设计 token（`variables.css`）需同步说明影响范围（亮/暗模式都需测试）。

---

## 16. 给 Claude 的具体行为约束

1. **新增 UI** → 优先复用 `components/common/`；如不存在再添加，并保持 `Base*` 命名。
2. **新增接口调用** → 写到对应 `*.service.ts`，**禁止**在组件内直接 `axios.get`。
3. **新增样式** → 优先 utility class，颜色用 token；不要引入第三方 UI 库。
4. **新增 store** → 单独文件 `xxx.store.ts`，setup 写法。
5. **新增页面** → 在 `pages/<domain>/` 下新建 `XxxPage.vue`（必要时新建领域目录），
   并在 `routes.ts` 同步注册。**禁止**在 `pages/` 根目录直接放页面文件。
6. **任何文案** → 走 i18n，不要硬编码字符串。
7. **响应式 / 无障碍** → 桌面布局优先，但需保留移动端折行；交互元素加 `aria-label` / 可见焦点环。
8. **不要** 创建额外的 README/MD 文件，除非用户显式要求。

按以上规则保持目录整洁、风格一致即可。
