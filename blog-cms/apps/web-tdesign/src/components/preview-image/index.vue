<script lang="ts" setup>
// 缩略图 + 大图预览的公共组件。
// 使用：
//   <PreviewImage :src="row.image_url" :thumb="row.thumbnail_url" :alt="row.title" class="size-12 rounded object-cover" />
//   <PreviewImage :src="form.imageUrl" class="size-full object-cover" />
// 点击缩略图会弹出 TImageViewer 进行放大查看（支持滚轮缩放 / 拖拽 / 旋转）。
// 父组件传入的 class / style 会下发到内部 <img> 元素，便于直接控制尺寸。
import { computed, ref } from 'vue';

import { ImageViewer as TImageViewer } from 'tdesign-vue-next';

defineOptions({ inheritAttrs: false, name: 'PreviewImage' });

const props = withDefaults(
  defineProps<{
    alt?: string;
    src?: null | string;
    thumb?: null | string;
  }>(),
  {
    alt: '',
    src: '',
    thumb: '',
  },
);

const visible = ref(false);

const previewSrc = computed(() => props.thumb || props.src || '');
const fullSrcs = computed(() => (props.src ? [props.src] : []));
const hasFull = computed(() => fullSrcs.value.length > 0);

function open(event: MouseEvent) {
  if (!hasFull.value) return;
  event.stopPropagation();
  event.preventDefault();
  visible.value = true;
}
</script>

<template>
  <img
    v-if="previewSrc"
    v-bind="$attrs"
    :alt="alt"
    :src="previewSrc"
    :class="hasFull ? 'cursor-zoom-in' : ''"
    @click="open"
  />
  <TImageViewer
    v-if="hasFull"
    v-model:visible="visible"
    :images="fullSrcs"
    :default-index="0"
  />
</template>
