import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import AutoImport from 'unplugin-auto-import/vite';
import Components from 'unplugin-vue-components/vite';
import path from 'node:path';
// https://vitejs.dev/config/
export default defineConfig(function (_a) {
    var mode = _a.mode;
    var env = loadEnv(mode, process.cwd(), '');
    return {
        plugins: [
            vue(),
            AutoImport({
                imports: ['vue', 'vue-router', 'pinia', '@vueuse/core'],
                dts: 'src/types/auto-imports.d.ts',
                eslintrc: {
                    enabled: true,
                    filepath: './.eslintrc-auto-import.json',
                },
            }),
            Components({
                dirs: ['src/components'],
                extensions: ['vue'],
                deep: true,
                dts: 'src/types/components.d.ts',
            }),
        ],
        resolve: {
            alias: {
                '@': path.resolve(__dirname, 'src'),
            },
        },
        css: {
            preprocessorOptions: {
            // tailwind via postcss; nothing extra needed
            },
        },
        server: {
            host: '0.0.0.0',
            port: Number(env.VITE_PORT) || 5173,
            open: true,
            proxy: {
                '/api': {
                    target: env.VITE_API_BASE_URL || 'http://localhost:8000',
                    changeOrigin: true,
                    rewrite: function (p) { return p.replace(/^\/api/, '/api'); },
                },
            },
        },
        build: {
            target: 'es2020',
            sourcemap: mode !== 'production',
            cssCodeSplit: true,
            chunkSizeWarningLimit: 1500,
            rollupOptions: {
                output: {
                    manualChunks: {
                        vue: ['vue', 'vue-router', 'pinia'],
                        markdown: ['marked', 'marked-highlight', 'highlight.js', 'dompurify'],
                    },
                },
            },
        },
        test: {
            environment: 'happy-dom',
            globals: true,
            setupFiles: ['src/test/setup.ts'],
            coverage: {
                provider: 'v8',
                reporter: ['text', 'html'],
            },
        },
    };
});
