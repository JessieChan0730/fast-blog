import type { Options as HtmlMinifierOptions } from 'html-minifier-terser';
import type { PluginOption } from 'vite';

import { minify } from 'html-minifier-terser';

const HTML_MINIFY_OPTIONS = {
  collapseWhitespace: true,
  minifyCSS: true,
  minifyJS: true,
  removeComments: true,
  removeRedundantAttributes: true,
  removeScriptTypeAttributes: true,
  removeStyleLinkTypeAttributes: true,
  useShortDoctype: true,
} as const;

const VITE_ENV_PLACEHOLDER_RE = /%VITE_[A-Z\d_]+%/g;

function viteHtmlPlugin(options: HtmlMinifierOptions = {}): PluginOption {
  return {
    name: 'vben-native-html',
    transformIndexHtml: {
      order: 'post',
      async handler(html, ctx) {
        if (!ctx.bundle) {
          return html;
        }
        const minifiedHtml = await minify(html, {
          ...HTML_MINIFY_OPTIONS,
          ...options,
        });
        const placeholders = minifiedHtml.match(VITE_ENV_PLACEHOLDER_RE);
        if (placeholders) {
          throw new Error(
            `Unresolved Vite env placeholders in index.html: ${[
              ...new Set(placeholders),
            ].join(', ')}`,
          );
        }
        return minifiedHtml;
      },
    },
  };
}

export { viteHtmlPlugin };
