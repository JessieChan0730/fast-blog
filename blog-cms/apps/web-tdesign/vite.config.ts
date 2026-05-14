import { defineConfig } from '@vben/vite-config';

export default defineConfig(async () => {
  return {
    application: {},
    vite: {
      server: {
        proxy: {
          '/api': {
            changeOrigin: true,
            rewrite: (path) => path.replace(/^\/api/, '/api/v1'),
            // blog-api FastAPI dev server
            target: 'http://localhost:8000',
            ws: true,
          },
        },
      },
    },
  };
});
