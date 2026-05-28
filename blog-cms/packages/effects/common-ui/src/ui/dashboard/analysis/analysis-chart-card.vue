<script setup lang="ts">
import { Card, CardContent, CardHeader, CardTitle } from '@vben-core/shadcn-ui';

interface Props {
  title: string;
}

defineOptions({
  name: 'AnalysisChartCard',
});

withDefaults(defineProps<Props>(), {});
</script>

<template>
  <Card>
    <CardHeader>
      <div
        v-if="$slots.actions"
        class="flex w-full items-center justify-between gap-3"
      >
        <CardTitle class="min-w-0 text-xl">{{ title }}</CardTitle>
        <div class="flex shrink-0 items-center">
          <slot name="actions"></slot>
        </div>
      </div>
      <CardTitle v-else class="text-xl">{{ title }}</CardTitle>
    </CardHeader>
    <CardContent>
      <slot></slot>
    </CardContent>
  </Card>
</template>
