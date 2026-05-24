<script lang="ts" setup>
import { Page } from '@vben/common-ui';

import { Card as TCard } from 'tdesign-vue-next';

import { $t } from '#/locales';

defineOptions({ name: 'SiteConfig' });
</script>

<template>
  <Page :title="$t('page.site.config')" description="">
    <TCard :bordered="false">
      <div class="text-muted-foreground text-sm">
        {{ $t('page.site.configPlaceholder') }}
      </div>
    </TCard>
  </Page>
</template>
