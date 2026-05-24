import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    name: 'FriendLinks',
    path: '/friend-links',
    component: () => import('#/views/friend-links/index.vue'),
    meta: {
      accessCodes: ['friend_link:read'],
      icon: 'lucide:link-2',
      order: 300,
      title: $t('page.friendLinks.title'),
    },
  },
];

export default routes;
