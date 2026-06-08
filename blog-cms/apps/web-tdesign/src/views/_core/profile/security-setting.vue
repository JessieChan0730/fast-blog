<script setup lang="ts">
import { $t } from '#/locales';

//
// 该 Tab 依赖的字段（密保手机、密保问题、MFA 等）在 blog-api 尚未实现，
// 等后端补齐相应模型与接口后再恢复真实表单。
//
</script>
<template>
  <div
    class="flex h-60 flex-col items-center justify-center gap-2 text-muted-foreground"
  >
    <span class="text-base font-medium">{{
      $t('page.profile.security.comingSoon')
    }}</span>
    <span class="text-xs">
      {{ $t('page.profile.security.comingSoonHint') }}
    </span>
  </div>
</template>
