# blog-view

FastBlog 访客前台模块，负责博客浏览、文章详情、照片墙、友链、站点信息展示等页面。

## 目录结构

```text
blog-view/
├── public/               # 静态公开资源
├── scripts/              # 辅助脚本
├── src/
│   ├── assets/           # 样式、图片、图标等资源
│   ├── components/       # 通用组件
│   ├── composables/      # 组合式函数
│   ├── locales/          # 国际化文案
│   ├── pages/            # 页面组件
│   ├── router/           # 路由配置
│   ├── services/         # API 请求封装
│   ├── stores/           # Pinia 状态
│   ├── test/             # 测试配置
│   ├── types/            # 类型声明
│   ├── utils/            # 工具函数
│   ├── App.vue
│   └── main.ts
├── index.html
├── package.json
├── tailwind.config.ts
├── vite.config.ts
└── README.md
```

## 环境要求

- Node.js >= 18.0.0
- pnpm
- 已启动的 `blog-api`，默认地址为 `http://localhost:8000`

## 本地运行

### 1. 安装依赖

```bash
cd blog-view
pnpm install
```

### 2. 准备环境变量

开发环境默认读取 `.env.development`：

```env
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_STATIC_BASE_URL=http://localhost:8000
VITE_PORT=5173
```

如果后端端口或域名不同，修改上述地址即可。

### 3. 启动服务

```bash
pnpm dev
```

默认访问：

```text
http://localhost:5173
```

## 测试与检查

```bash
# 单元测试
pnpm test:run

# 类型检查
pnpm type-check

# i18n 文案检查
pnpm check:i18n

# ESLint 检查并自动修复
pnpm lint

# 生产构建验证
pnpm build
```
