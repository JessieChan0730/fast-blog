<script lang="ts" setup>
// 必填项红色星号标记。一般放在 <TFormItem> 的 label 末尾。
// 使用：
//   <TFormItem name="username">
//     <template #label>
//       用户名<RequiredMark />
//     </template>
//   </TFormItem>
// 条件必填（如仅新建时必填）直接在使用处加 v-if：
//   <RequiredMark v-if="!editing" />
defineOptions({ name: 'RequiredMark' });
</script>

<template>
  <span aria-label="required" class="text-destructive ml-0.5 align-top">*</span>
</template>
