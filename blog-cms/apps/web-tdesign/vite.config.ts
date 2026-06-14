import { defineConfig } from '@vben/vite-config';

export default defineConfig(async () => {
  return {
    application: {},
    vite: {
      server: {
        // 启动 dev server 后自动在默认浏览器打开
        open: true,
        proxy: {
          '/api': {
            changeOrigin: true,
            rewrite: (path) => path.replace(/^\/api/, '/api/v1'),
            // blog-api FastAPI dev server
            target: 'http://localhost:8000',
            ws: true,
          },
          // 静态资源由 FastAPI StaticFiles 直接提供（上传的头像等）。
          // 生产由 Nginx 直接 alias 到磁盘，前后端 origin 相同时这条无效；
          // 仅 dev 需要把 5999 上的 /static 透到 8000。
          '/static': {
            changeOrigin: true,
            target: 'http://localhost:8000',
          },
        },
      },
    },
  };
});
