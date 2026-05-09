# blog-view

博客前台应用，基于 Vue 3 + Vite 构建，负责博客列表、文章详情、评论、相册、友链和站点基础信息展示。

## 技术栈

- Vue 3：前端框架，使用 SFC 与 Composition API。
- TypeScript：提供严格类型检查。
- Vite：开发服务器与生产构建工具。
- Vue Router：页面路由。
- Pinia：全局状态管理，配合 `pinia-plugin-persistedstate` 做本地持久化。
- Tailwind CSS：样式系统，语义化颜色变量定义在 `src/assets/styles/`。
- i18next / i18next-vue：国际化。
- Axios：HTTP 请求客户端。
- marked / highlight.js / DOMPurify：Markdown 渲染、代码高亮与内容清洗。
- Vitest + happy-dom：单元测试环境。
- ESLint + Prettier：代码检查与格式化。

## 目录速览

```text
blog-view/
├─ public/                 # 静态公开资源
├─ src/
│  ├─ assets/              # 全局样式、图片、图标
│  ├─ components/          # 可复用组件
│  ├─ composables/         # 组合式逻辑
│  ├─ locales/             # 多语言文案
│  ├─ pages/               # 页面级组件
│  ├─ router/              # 路由配置
│  ├─ services/            # API 请求封装
│  ├─ stores/              # Pinia 状态
│  ├─ test/                # 测试初始化与辅助配置
│  ├─ types/               # TypeScript 类型声明
│  └─ utils/               # 通用工具函数
├─ .env.development        # 开发环境变量
├─ .env.production         # 生产环境变量
├─ vite.config.ts          # Vite 配置
├─ tailwind.config.ts      # Tailwind 配置
└─ package.json            # 脚本与依赖声明
```

## 环境要求

- Node.js `>= 18.0.0`
- pnpm
- 后端 API 服务默认运行在 `http://localhost:8000`

开发环境变量位于 `.env.development`：

```env
VITE_APP_TITLE=Neuromancer
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_PORT=5173
VITE_USE_MOCK=true
```

## 快速开始（开发环境）

安装依赖：

```bash
pnpm install
```

启动开发服务器：

```bash
pnpm dev
```

默认访问地址：

```text
http://localhost:5173
```

常用命令：

```bash
pnpm type-check   # TypeScript 类型检查
pnpm lint         # ESLint 检查并自动修复
pnpm format       # Prettier 格式化 src 目录
pnpm test:run     # 运行单元测试
pnpm build        # 类型检查并构建生产包
pnpm preview      # 本地预览生产构建
```

## 注意事项

- 项目使用 `@/` 指向 `src/`，新增模块优先使用别名导入。
- 开发服务器会代理 `/api` 与 `/static` 请求，代理目标由 `.env.development` 中的 `VITE_API_BASE_URL` 和 `VITE_STATIC_BASE_URL` 控制。
- `pnpm lint` 会自动修复文件，提交前建议先确认 diff。
- `src/types/auto-imports.d.ts` 与 `src/types/components.d.ts` 由 Vite 插件生成，修改自动导入配置后需要重新启动开发服务器。
- 图标资源集中放在 `src/assets/icons/`，页面里优先复用已有图标文件。
- 生产构建输出到 `dist/`，该目录不应手动维护。
