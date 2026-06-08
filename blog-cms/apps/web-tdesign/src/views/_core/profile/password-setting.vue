<script setup lang="ts">
import type { VbenFormSchema } from '#/adapter/form';

import { computed, ref } from 'vue';

import { ProfilePasswordSetting, z } from '@vben/common-ui';

import { message } from '#/adapter/tdesign';
import { changeMyPasswordApi } from '#/api';
import { $t } from '#/locales';
import { useAuthStore } from '#/store';

const authStore = useAuthStore();
const submitting = ref(false);

const formSchema = computed((): VbenFormSchema[] => {
  return [
    {
      fieldName: 'oldPassword',
      label: $t('page.profile.passwordForm.oldPassword'),
      component: 'VbenInputPassword',
      componentProps: {
        placeholder: $t('page.profile.passwordForm.oldPasswordPlaceholder'),
      },
      rules: z
        .string({
          required_error: $t('page.profile.passwordForm.oldPasswordRequired'),
        })
        .min(1, {
          message: $t('page.profile.passwordForm.oldPasswordRequired'),
        }),
    },
    {
      fieldName: 'newPassword',
      label: $t('page.profile.passwordForm.newPassword'),
      component: 'VbenInputPassword',
      componentProps: {
        passwordStrength: true,
        placeholder: $t('page.profile.passwordForm.newPasswordPlaceholder'),
      },
      rules: z
        .string({
          required_error: $t('page.profile.passwordForm.newPasswordRequired'),
        })
        .min(6, { message: $t('page.profile.passwordForm.newPasswordMin') })
        .max(128, { message: $t('page.profile.passwordForm.newPasswordMax') }),
    },
    {
      fieldName: 'confirmPassword',
      label: $t('page.profile.passwordForm.confirmPassword'),
      component: 'VbenInputPassword',
      componentProps: {
        passwordStrength: true,
        placeholder: $t('page.profile.passwordForm.confirmPasswordPlaceholder'),
      },
      dependencies: {
        rules(values) {
          const { newPassword } = values;
          return z
            .string({
              required_error: $t(
                'page.profile.passwordForm.confirmPasswordRequired',
              ),
            })
            .min(1, {
              message: $t('page.profile.passwordForm.confirmPasswordRequired'),
            })
            .refine((value) => value === newPassword, {
              message: $t('page.profile.passwordForm.passwordMismatch'),
            });
        },
        triggerFields: ['newPassword'],
      },
    },
  ];
});

async function handleSubmit(values: Record<string, any>) {
  if (submitting.value) return;
  submitting.value = true;
  try {
    await changeMyPasswordApi({
      new_password: values.newPassword,
      old_password: values.oldPassword,
    });
    message.success($t('page.profile.passwordForm.changeSuccess'));
    await authStore.logout();
  } catch (error: any) {
    const detail =
      error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      $t('page.profile.passwordForm.changeFailed');
    message.error(detail);
  } finally {
    submitting.value = false;
  }
}
</script>
<template>
  <ProfilePasswordSetting
    :form-schema="formSchema"
    @submit="handleSubmit"
  />
</template>
