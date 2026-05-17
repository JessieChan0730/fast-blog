<script setup lang="ts">
import type { ComponentPublicInstance } from 'vue';

import { computed, nextTick, ref, useAttrs, watch } from 'vue';

defineOptions({
  inheritAttrs: false,
  name: 'VerificationCodeInput',
});

const {
  autofocus = false,
  codeLength = 6,
  disabled = false,
} = defineProps<{
  autofocus?: boolean;
  codeLength?: number;
  disabled?: boolean;
}>();

const emit = defineEmits<{
  complete: [value: string];
}>();

const modelValue = defineModel<string>({ default: '' });
const attrs = useAttrs();
const inputRefs = ref<HTMLInputElement[]>([]);
const inputValue = ref<string[]>(Array.from({ length: codeLength }, () => ''));

const indexes = computed(() =>
  Array.from({ length: codeLength }, (_, index) => index),
);

watch(
  () => modelValue.value,
  (value) => {
    const chars = normalizeCode(value);
    const next = Array.from(
      { length: codeLength },
      (_, index) => chars[index] ?? '',
    );
    if (next.join('') !== inputValue.value.join('')) {
      inputValue.value = next;
    }
  },
  { immediate: true },
);

watch(inputValue, (value) => {
  const next = normalizeCode(value.join(''));
  if (next !== modelValue.value) {
    modelValue.value = next;
  }
});

function normalizeCode(value = '') {
  return value.replace(/\D/g, '').slice(0, codeLength);
}

function setInputRef(
  element: ComponentPublicInstance | Element | null,
  index: number,
) {
  if (element instanceof HTMLInputElement) {
    inputRefs.value[index] = element;
  }
}

function focus(index = 0) {
  inputRefs.value[index]?.focus();
  inputRefs.value[index]?.select();
}

function focusNext(index: number) {
  nextTick(() => focus(Math.min(index + 1, codeLength - 1)));
}

function focusPrevious(index: number) {
  nextTick(() => focus(Math.max(index - 1, 0)));
}

function updateValue(chars: string[], focusIndex?: number) {
  inputValue.value = Array.from(
    { length: codeLength },
    (_, index) => chars[index] ?? '',
  );
  const code = inputValue.value.join('');
  modelValue.value = code;
  if (code.length === codeLength) {
    emit('complete', code);
  }
  if (focusIndex !== undefined) {
    nextTick(() => focus(focusIndex));
  }
}

function handleInput(event: Event, index: number) {
  const target = event.target as HTMLInputElement;
  const value = normalizeCode(target.value);
  const next = [...inputValue.value];

  if (value.length > 1) {
    for (
      let offset = 0;
      offset < value.length && index + offset < codeLength;
      offset++
    ) {
      next[index + offset] = value[offset] ?? '';
    }
    updateValue(next, Math.min(index + value.length, codeLength - 1));
    return;
  }

  next[index] = value;
  updateValue(next);
  if (value) {
    focusNext(index);
  }
}

function handleKeydown(event: KeyboardEvent, index: number) {
  if (event.key === 'Backspace' && !inputValue.value[index]) {
    event.preventDefault();
    const previousIndex = Math.max(index - 1, 0);
    const next = [...inputValue.value];
    next[previousIndex] = '';
    updateValue(next, previousIndex);
    return;
  }

  if (event.key === 'ArrowLeft') {
    event.preventDefault();
    focusPrevious(index);
    return;
  }

  if (event.key === 'ArrowRight') {
    event.preventDefault();
    focusNext(index);
  }
}

function handlePaste(event: ClipboardEvent, index: number) {
  const pasted = normalizeCode(event.clipboardData?.getData('text') ?? '');
  if (!pasted) return;

  event.preventDefault();
  const next = [...inputValue.value];
  for (
    let offset = 0;
    offset < pasted.length && index + offset < codeLength;
    offset++
  ) {
    next[index + offset] = pasted[offset] ?? '';
  }
  updateValue(next, Math.min(index + pasted.length, codeLength - 1));
}

defineExpose({ focus });
</script>

<template>
  <div class="flex w-full justify-center gap-3" v-bind="attrs">
    <input
      v-for="index in indexes"
      :key="index"
      :ref="(el) => setInputRef(el, index)"
      :autofocus="autofocus && index === 0"
      :disabled="disabled"
      :value="inputValue[index]"
      autocomplete="one-time-code"
      class="border-input bg-background size-13 rounded-md border text-center text-lg font-medium tabular-nums transition-colors focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20 disabled:cursor-not-allowed disabled:opacity-60"
      inputmode="numeric"
      maxlength="1"
      pattern="[0-9]*"
      type="text"
      @input="handleInput($event, index)"
      @keydown="handleKeydown($event, index)"
      @paste="handlePaste($event, index)"
    />
  </div>
</template>
