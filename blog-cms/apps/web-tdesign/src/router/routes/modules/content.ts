import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      authority: ['admin'],
      icon: 'lucide:file-text',
      order: 100,
      title: $t('page.content.title'),
    },
    name: 'Content',
    path: '/content',
    children: [
      {
        name: 'ContentArticles',
        path: '/content/articles',
        component: () => import('#/views/content/articles/index.vue'),
        meta: {
          authority: ['admin'],
          icon: 'lucide:file-text',
          title: $t('page.content.articles'),
        },
      },
      {
        name: 'ContentCategories',
        path: '/content/categories',
        component: () => import('#/views/content/categories/index.vue'),
        meta: {
          authority: ['admin'],
          icon: 'lucide:folder-tree',
          title: $t('page.content.categories'),
        },
      },
      {
        name: 'ContentComments',
        path: '/content/comments',
        component: () => import('#/views/content/comments/index.vue'),
        meta: {
          authority: ['admin'],
          icon: 'lucide:message-square',
          title: $t('page.content.comments'),
        },
      },
    ],
  },
];

export default routes;
