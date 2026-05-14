import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      authority: ['admin'],
      icon: 'lucide:settings',
      order: 400,
      title: $t('page.site.title'),
    },
    name: 'Site',
    path: '/site',
    children: [
      {
        name: 'SiteProfile',
        path: '/site/profile',
        component: () => import('#/views/site/profile/index.vue'),
        meta: {
          authority: ['admin'],
          icon: 'lucide:id-card',
          title: $t('page.site.profile'),
        },
      },
      {
        name: 'SiteConfig',
        path: '/site/config',
        component: () => import('#/views/site/config/index.vue'),
        meta: {
          authority: ['admin'],
          icon: 'lucide:cog',
          title: $t('page.site.config'),
        },
      },
    ],
  },
];

export default routes;
