import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    name: 'Photos',
    path: '/photos',
    component: () => import('#/views/photos/index.vue'),
    meta: {
      accessCodes: ['photo:read'],
      icon: 'lucide:images',
      order: 200,
      title: $t('page.photos.title'),
    },
  },
];

export default routes;
