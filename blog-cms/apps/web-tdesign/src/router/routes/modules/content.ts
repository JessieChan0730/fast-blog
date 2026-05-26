import type { RouteRecordRaw } from 'vue-router';

import { $t } from '#/locales';

const routes: RouteRecordRaw[] = [
  {
    meta: {
      accessCodes: ['article:read', 'category:read', 'comment:read', 'tag:read'],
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
          accessCodes: ['article:read'],
          icon: 'lucide:file-text',
          title: $t('page.content.articles'),
        },
      },
      {
        name: 'ContentArticleEdit',
        path: '/content/articles/edit/:id?',
        component: () => import('#/views/content/articles/edit.vue'),
        meta: {
          accessCodes: ['article:read'],
          activePath: '/content/articles',
          hideInMenu: true,
          icon: 'lucide:file-text',
          title: $t('page.content.articleEdit'),
        },
      },
      {
        name: 'ContentCategories',
        path: '/content/categories',
        component: () => import('#/views/content/categories/index.vue'),
        meta: {
          accessCodes: ['category:read'],
          icon: 'lucide:folder-tree',
          title: $t('page.content.categories'),
        },
      },
      {
        name: 'ContentComments',
        path: '/content/comments',
        component: () => import('#/views/content/comments/index.vue'),
        meta: {
          accessCodes: ['comment:read'],
          icon: 'lucide:message-square',
          title: $t('page.content.comments'),
        },
      },
      {
        name: 'ContentTags',
        path: '/content/tags',
        component: () => import('#/views/content/tags/index.vue'),
        meta: {
          accessCodes: ['tag:read'],
          icon: 'lucide:tags',
          title: $t('page.content.tags'),
        },
      },
    ],
  },
];

export default routes;
