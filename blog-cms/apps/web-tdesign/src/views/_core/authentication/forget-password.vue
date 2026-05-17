<script lang="ts" setup>
import type { VbenFormSchema } from '@vben/common-ui';
import type { Recordable } from '@vben/types';

import { computed, ref } from 'vue';
import { useRouter } from 'vue-router';

import { AuthenticationForgetPassword, z } from '@vben/common-ui';
import { $t } from '@vben/locales';

import { notification } from '#/adapter/tdesign';
import {
  requestPasswordResetApi,
  verifyPasswordResetCodeApi,
} from '#/api';

defineOptions({ name: 'ForgetPassword' });

type Role = 'normal' | 'super';
type Step = 'code' | 'role';

const router = useRouter();
const loading = ref(false);
const step = ref<Step>('role');

const role = ref<Role>('super');

// Carried into step 2 so verify-code knows whose code is being checked.
const submittedUsername = ref('');

const roleFormSchema = computed((): VbenFormSchema[] => {
  return [
    {
      component: 'VbenSelect',
      componentProps: {
        options: [
          {
            label: $t('authentication.iAmSuperAdmin'),
            value: 'super',
          },
          {
            label: $t('authentication.iAmNormalUser'),
            value: 'normal',
          },
        ],
        placeholder: $t('authentication.roleStepSubtitle'),
      },
      defaultValue: role.value,
      fieldName: 'role',
      label: $t('authentication.roleStepTitle'),
      rules: z.enum(['super', 'normal']),
    },
    {
      component: 'VbenInput',
      componentProps: {
        placeholder: $t('authentication.yourUsernameTip'),
      },
      fieldName: 'username',
      label: $t('authentication.yourUsernameLabel'),
      rules: z
        .string({ required_error: $t('authentication.yourUsernameTip') })
        .min(1, { message: $t('authentication.yourUsernameTip') })
        .max(64),
    },
  ];
});

const codeFormSchema = computed((): VbenFormSchema[] => {
  return [
    {
      component: 'VerificationCodeInput',
      componentProps: {
        autofocus: true,
        codeLength: 6,
      },
      fieldName: 'code',
      label: $t('authentication.verificationCodeLabel'),
      rules: z
        .string()
        .min(1, { message: $t('authentication.verificationCodeTip') })
        .regex(/^\d{6}$/, {
          message: $t('authentication.verificationCodePattern'),
        }),
    },
  ];
});

const codeHint = computed(() => {
  if (role.value === 'super') {
    return $t('authentication.codeHintSuperSent');
  }
  return $t('authentication.codeHintAskAdmin');
});

const codeStepSubtitle = computed(() => {
  return role.value === 'super'
    ? $t('authentication.codeStepSubtitleSuper')
    : $t('authentication.codeStepSubtitleNormal');
});

async function handleRoleSubmit(values: Recordable<any>) {
  if (loading.value) return;
  loading.value = true;
  try {
    const nextRole = values.role as Role;
    const username = String(values.username ?? '').trim();
    await requestPasswordResetApi({ role: nextRole, username });
    role.value = nextRole;
    submittedUsername.value = username;
    step.value = 'code';
  } catch (error: any) {
    const detail =
      error?.response?.data?.detail ??
      error?.response?.data?.err ??
      $t('authentication.requestResetCodeFailed');
    notification.error({
      title: $t('authentication.requestResetCodeFailed'),
      content: typeof detail === 'string' ? detail : undefined,
      duration: 4000,
    });
  } finally {
    loading.value = false;
  }
}

async function handleCodeSubmit(values: Recordable<any>) {
  if (!submittedUsername.value) {
    step.value = 'role';
    return;
  }
  loading.value = true;
  try {
    const { token } = await verifyPasswordResetCodeApi(
      submittedUsername.value,
      values.code,
    );
    await router.push({
      path: '/auth/reset-password',
      query: { token },
    });
  } catch (error: any) {
    const detail =
      error?.response?.data?.detail ??
      error?.response?.data?.err ??
      $t('authentication.verifyCodeFailed');
    notification.error({
      title: $t('authentication.verifyCodeFailed'),
      content: typeof detail === 'string' ? detail : undefined,
      duration: 4000,
    });
  } finally {
    loading.value = false;
  }
}

function goBackToRole() {
  step.value = 'role';
}
</script>

<template>
  <AuthenticationForgetPassword
    v-if="step === 'role'"
    :form-schema="roleFormSchema"
    :loading="loading"
    @submit="handleRoleSubmit"
  >
    <template #title>
      {{ $t('authentication.forgetPassword') }}
    </template>
    <template #subTitle>
      {{ $t('authentication.forgetPasswordSubtitle') }}
    </template>
  </AuthenticationForgetPassword>
  <div v-else>
    <div
      class="border-primary/30 bg-primary/5 text-primary mb-4 rounded-md border px-3 py-2 text-sm"
    >
      {{ codeHint }}
    </div>
    <AuthenticationForgetPassword
      :form-schema="codeFormSchema"
      :loading="loading"
      :submit-button-text="$t('authentication.verifyCode')"
      @submit="handleCodeSubmit"
    >
      <template #title>
        {{ $t('authentication.codeStepTitle') }}
      </template>
      <template #subTitle>
        {{ codeStepSubtitle }}
      </template>
    </AuthenticationForgetPassword>
    <div class="mt-3 text-center text-sm">
      <a
        class="text-primary cursor-pointer hover:underline"
        @click="goBackToRole"
      >
        {{ $t('authentication.resendCode') }}
      </a>
    </div>
  </div>
</template>
