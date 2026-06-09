import type { SupportedLanguagesType } from '@vben/locales';
import type { RouteRecordStringComponent } from '@vben/types';

import { i18n } from '@vben/locales';

/**
 * Backend-driven CMS route titles, localized.
 *
 * The route tree from `GET /cms-menus/my` carries Chinese `meta.title`
 * literals plus an optional `meta.enTitle`. Vue-i18n can only translate keys,
 * not arbitrary strings, so we register both titles as dynamic messages under
 * the `cmsRoute` namespace (keyed by the route's unique `name`) and rewrite
 * `meta.title` to the matching key. Every existing `$t(meta.title)` call across
 * the sidebar menu, tab bar, breadcrumb, and document title then resolves and
 * reacts to locale changes automatically — no per-render-site changes needed.
 */

const NAMESPACE = 'cmsRoute';

// { 'zh-CN': { RouteName: '<zh title>' }, 'en-US': { RouteName: 'Route Management' } }
const titleCache: Record<string, Record<string, string>> = {};

function isSupportedLanguage(value: string): value is SupportedLanguagesType {
  return value === 'zh-CN' || value === 'en-US';
}

interface RouteMetaWithEnTitle {
  enTitle?: string;
  title?: string;
}

function titleKey(name: string): string {
  return `${NAMESPACE}.${name}`;
}

/**
 * Messages for the `cmsRoute` namespace in a given language. Consumed by the
 * app's `loadMessages` hook so the titles survive the `setLocaleMessage`
 * (replace) that `loadLocaleMessages` performs on every locale switch.
 */
export function getCmsRouteTitleMessages(
  lang: SupportedLanguagesType,
): Record<string, string> {
  return titleCache[lang] ?? {};
}

/**
 * Walk the backend route tree, cache each node's localized titles, and rewrite
 * `meta.title` to a stable i18n key. Returns the same (mutated) tree.
 */
export function registerCmsRouteTitles(
  routes: RouteRecordStringComponent[],
): RouteRecordStringComponent[] {
  const walk = (nodes: RouteRecordStringComponent[]) => {
    for (const node of nodes) {
      const meta = node.meta as RouteMetaWithEnTitle | undefined;
      const name = typeof node.name === 'string' ? node.name : undefined;
      const zh = meta?.title;
      if (meta && name && zh) {
        (titleCache['zh-CN'] ??= {})[name] = zh;
        (titleCache['en-US'] ??= {})[name] = meta.enTitle?.trim() || zh;
        meta.title = titleKey(name);
        delete meta.enTitle;
      }
      if (node.children?.length) {
        walk(node.children);
      }
    }
  };
  walk(routes);

  // `loadMessages` already ran for the active locale at startup (before login),
  // so merge the freshly-cached titles into the current locale right now.
  // Later locale switches pick them up through the `loadMessages` hook.
  const current = i18n.global.locale.value;
  if (isSupportedLanguage(current)) {
    i18n.global.mergeLocaleMessage(current, {
      [NAMESPACE]: getCmsRouteTitleMessages(current),
    });
  }

  return routes;
}
