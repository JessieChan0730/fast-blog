<script setup lang="ts">
import { $t } from '#/locales';

//
// 通知偏好（站内信开关等）依赖 blog-api 提供 notification_preferences 模型，
// 该能力尚未实现，先以占位形式存在，后续接入后再启用。
//
</script>
<template>
  <div
    class="flex h-60 flex-col items-center justify-center gap-2 text-muted-foreground"
  >
    <span class="text-base font-medium">{{
      $t('page.profile.notification.comingSoon')
    }}</span>
    <span class="text-xs">
      {{ $t('page.profile.notification.comingSoonHint') }}
    </span>
  </div>
</template>
