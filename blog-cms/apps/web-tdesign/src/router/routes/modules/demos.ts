import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      authority: ['admin'],
      icon: 'ic:baseline-view-in-ar',
      keepAlive: true,
      order: 1000,
      title: $t('demos.title'),
    },
    name: 'Demos',
    path: '/demos',
    children: [
      {
        meta: {
          authority: ['admin'],
          title: $t('demos.tdesign'),
        },
        name: 'TDesignDemos',
        path: '/demos/tdesign',
        component: () => import('#/views/demos/tdesign/index.vue'),
      },
    ],
  },
];

export default routes;
