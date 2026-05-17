<script lang="ts" setup>
import type { NotificationItem } from '@vben/layouts';

import type { NotificationRaw } from '#/api';

import { computed, onMounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { AuthenticationLoginExpiredModal } from '@vben/common-ui';
import { VBEN_DOC_URL, VBEN_GITHUB_URL } from '@vben/constants';
import { useWatermark } from '@vben/hooks';
import { BookOpenText, CircleHelp, SvgGithubIcon } from '@vben/icons';
import {
  BasicLayout,
  LockScreen,
  Notification,
  UserDropdown,
} from '@vben/layouts';
import { preferences, usePreferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';
import { openWindow } from '@vben/utils';

import {
  listNotificationsApi,
  markAllNotificationsReadApi,
  markNotificationReadApi,
} from '#/api';
import { $t } from '#/locales';
import { useAuthStore } from '#/store';
import LoginForm from '#/views/_core/authentication/login.vue';

const notifications = ref<NotificationItem[]>([]);

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();
const authStore = useAuthStore();
const accessStore = useAccessStore();
const { destroyWatermark, updateWatermark } = useWatermark();
const { isDark } = usePreferences();
const showDot = computed(() => notifications.value.length > 0);

interface ParsedNotificationContent {
  code?: string;
  email?: null | string;
  expires_at?: string;
  username?: string;
}

const menus = computed(() => [
  {
    handler: () => {
      router.push({ name: 'Profile' });
    },
    icon: 'lucide:user',
    text: $t('page.auth.profile'),
  },
  {
    handler: () => {
      openWindow(VBEN_DOC_URL, {
        target: '_blank',
      });
    },
    icon: BookOpenText,
    text: $t('ui.widgets.document'),
  },
  {
    handler: () => {
      openWindow(VBEN_GITHUB_URL, {
        target: '_blank',
      });
    },
    icon: SvgGithubIcon,
    text: 'GitHub',
  },
  {
    handler: () => {
      openWindow(`${VBEN_GITHUB_URL}/issues`, {
        target: '_blank',
      });
    },
    icon: CircleHelp,
    text: $t('ui.widgets.qa'),
  },
]);

const avatar = computed(() => {
  return userStore.userInfo?.avatar ?? preferences.app.defaultAvatar;
});

async function handleLogout() {
  await authStore.logout(false);
}

function tryParseJson(
  value: null | string | undefined,
): null | ParsedNotificationContent {
  if (!value) return null;
  try {
    return JSON.parse(value) as ParsedNotificationContent;
  } catch {
    return null;
  }
}

function formatNotificationDate(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function mapNotification(item: NotificationRaw): NotificationItem {
  const parsed = tryParseJson(item.content);
  const messageParts = [
    parsed?.username ? `User: ${parsed.username}` : undefined,
    parsed?.email ? `Email: ${parsed.email}` : undefined,
    parsed?.code ? `Code: ${parsed.code}` : undefined,
    parsed?.expires_at
      ? `Expires: ${formatNotificationDate(parsed.expires_at)}`
      : undefined,
  ].filter(Boolean);

  return {
    id: item.id,
    avatar: `https://avatar.vercel.sh/${encodeURIComponent(item.type || 'notification')}.svg?text=N`,
    date: formatNotificationDate(item.created_at),
    isRead: item.read,
    link: '/system/notifications',
    message:
      messageParts.length > 0 ? messageParts.join(' / ') : (item.content ?? ''),
    title: item.title,
    type: item.type,
  };
}

async function loadHeaderNotifications() {
  try {
    const res = await listNotificationsApi({
      page: 1,
      size: 8,
      unread_only: true,
    });
    notifications.value = res.items.map(mapNotification);
  } catch {
    notifications.value = [];
  }
}

async function markRead(id: number | string) {
  await markNotificationReadApi(Number(id));
  notifications.value = notifications.value.filter((item) => item.id !== id);
}

async function handleMakeAll() {
  if (notifications.value.length <= 0) return;
  await markAllNotificationsReadApi();
  notifications.value = [];
}

const viewAll = () => {
  router.push('/system/notifications');
};

const handleClick = async (item: NotificationItem) => {
  if (item.id && !item.isRead) {
    await markRead(item.id);
  }
  // 如果通知项有链接，点击时跳转
  if (item.link) {
    navigateTo(item.link, item.query, item.state);
  }
};

onMounted(loadHeaderNotifications);

watch(
  () => route.fullPath,
  () => {
    loadHeaderNotifications();
  },
);

function navigateTo(
  link: string,
  query?: Record<string, any>,
  state?: Record<string, any>,
) {
  if (link.startsWith('http://') || link.startsWith('https://')) {
    // 外部链接，在新标签页打开
    window.open(link, '_blank');
  } else {
    // 内部路由链接，支持 query 参数和 state
    router.push({
      path: link,
      query: query || {},
      state,
    });
  }
}

watch(
  () => ({
    enable: preferences.app.watermark,
    content: preferences.app.watermarkContent,
    isDark: isDark.value,
  }),
  async ({ enable, content, isDark: isDarkValue }) => {
    if (enable) {
      const watermarkColor = isDarkValue
        ? 'rgba(255, 255, 255, 0.12)'
        : 'rgba(0, 0, 0, 0.12)';

      await updateWatermark({
        advancedStyle: {
          colorStops: [
            {
              color: watermarkColor,
              offset: 0,
            },
            {
              color: watermarkColor,
              offset: 1,
            },
          ],
          type: 'linear',
        },
        content:
          content ||
          `${userStore.userInfo?.username} - ${userStore.userInfo?.realName}`,
      });
    } else {
      destroyWatermark();
    }
  },
  {
    immediate: true,
  },
);
</script>

<template>
  <BasicLayout @clear-preferences-and-logout="handleLogout">
    <template #user-dropdown>
      <UserDropdown
        :avatar
        :menus
        :text="userStore.userInfo?.realName"
        :description="userStore.userInfo?.desc ?? ''"
        @logout="handleLogout"
      />
    </template>
    <template #notification>
      <Notification
        :dot="showDot"
        :notifications="notifications"
        @read="(item) => item.id && markRead(item.id)"
        @make-all="handleMakeAll"
        @on-click="handleClick"
        @view-all="viewAll"
      />
    </template>
    <template #extra>
      <AuthenticationLoginExpiredModal
        v-model:open="accessStore.loginExpired"
        :avatar
      >
        <LoginForm />
      </AuthenticationLoginExpiredModal>
    </template>
    <template #lock-screen>
      <LockScreen :avatar @to-login="handleLogout" />
    </template>
  </BasicLayout>
</template>
