<script lang="ts" setup>
import type { VbenFormSchema } from '@vben/common-ui';
import type { Recordable } from '@vben/types';

import { computed, onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { AuthenticationForgetPassword, z } from '@vben/common-ui';
import { $t } from '@vben/locales';

import { notification } from '#/adapter/tdesign';
import { resetPasswordApi } from '#/api';

defineOptions({ name: 'ResetPassword' });

const route = useRoute();
const router = useRouter();
const loading = ref(false);
const token = ref('');

const formSchema = computed((): VbenFormSchema[] => {
  return [
    {
      component: 'VbenInputPassword',
      componentProps: {
        passwordStrength: true,
        placeholder: $t('authentication.newPasswordTip'),
      },
      fieldName: 'new_password',
      label: $t('authentication.newPassword'),
      renderComponentContent: () => ({
        strengthText: () => $t('authentication.passwordStrength'),
      }),
      rules: z
        .string()
        .min(6, { message: $t('authentication.passwordTip') })
        .max(128),
    },
    {
      component: 'VbenInputPassword',
      componentProps: {
        placeholder: $t('authentication.confirmPassword'),
      },
      fieldName: 'confirm_password',
      label: $t('authentication.confirmPassword'),
      // Cross-field check runs on submit (see handleSubmit) because
      // VbenFormSchema rules are per-field; this rule only validates
      // presence here and lets the submit handler match the two values.
      rules: z
        .string()
        .min(6, { message: $t('authentication.passwordTip') })
        .max(128),
    },
  ];
});

async function handleSubmit(values: Recordable<any>) {
  if (values.new_password !== values.confirm_password) {
    notification.error({
      title: $t('authentication.confirmPasswordTip'),
      duration: 3000,
    });
    return;
  }
  if (!token.value) {
    notification.error({
      title: $t('authentication.resetTokenMissing'),
      content: $t('authentication.resetTokenMissingDesc'),
      duration: 4000,
    });
    return;
  }
  loading.value = true;
  try {
    await resetPasswordApi(token.value, values.new_password);
    notification.success({
      title: $t('authentication.resetPasswordSuccess'),
      content: $t('authentication.resetPasswordSuccessDesc'),
      duration: 4000,
    });
    await router.push('/auth/login');
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  const raw = route.query.token;
  token.value = typeof raw === 'string' ? raw : '';
  if (!token.value) {
    notification.error({
      title: $t('authentication.resetTokenMissing'),
      content: $t('authentication.resetTokenMissingDesc'),
      duration: 4000,
    });
  }
});
</script>

<template>
  <AuthenticationForgetPassword
    :form-schema="formSchema"
    :loading="loading"
    :submit-button-text="$t('authentication.resetPasswordSubmit')"
    @submit="handleSubmit"
  >
    <template #title>
      {{ $t('authentication.resetPassword') }} 🔑
    </template>
    <template #subTitle>
      {{ $t('authentication.resetPasswordSubtitle') }}
    </template>
  </AuthenticationForgetPassword>
</template>
