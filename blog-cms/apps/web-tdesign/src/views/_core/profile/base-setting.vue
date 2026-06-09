<script setup lang="ts">
import type { VbenFormSchema } from '#/adapter/form';

import { computed, onMounted, ref } from 'vue';

import { ProfileBaseSetting, VbenAvatar } from '@vben/common-ui';
import { preferences } from '@vben/preferences';

import { message } from '#/adapter/tdesign';
import {
  getMyProfileRawApi,
  updateMyProfileApi,
  uploadMediaApi,
} from '#/api';
import { $t } from '#/locales';
import { useAuthStore } from '#/store';

const authStore = useAuthStore();
const profileBaseSettingRef = ref();
const submitting = ref(false);
const uploading = ref(false);
const avatar = ref<string>('');
const originalUsername = ref<string>('');
const fileInputRef = ref<HTMLInputElement | null>(null);

const formSchema = computed((): VbenFormSchema[] => {
  return [
    {
      fieldName: 'nickname',
      component: 'Input',
      label: $t('page.profile.baseForm.nickname'),
      componentProps: {
        placeholder: $t('page.profile.baseForm.nicknamePlaceholder'),
      },
    },
    {
      fieldName: 'username',
      component: 'Input',
      label: $t('page.profile.baseForm.username'),
      componentProps: {
        placeholder: $t('page.profile.baseForm.usernamePlaceholder'),
      },
    },
    {
      fieldName: 'email',
      component: 'Input',
      label: $t('page.profile.baseForm.email'),
      componentProps: {
        placeholder: $t('page.profile.baseForm.emailPlaceholder'),
      },
    },
    {
      fieldName: 'roles',
      component: 'Input',
      label: $t('page.profile.baseForm.roles'),
      componentProps: {
        disabled: true,
        placeholder: $t('page.profile.baseForm.rolesPlaceholder'),
      },
    },
  ];
});

async function loadFormValues() {
  const raw = await getMyProfileRawApi();
  avatar.value = raw.avatar ?? '';
  originalUsername.value = raw.username;
  profileBaseSettingRef.value?.getFormApi().setValues({
    email: raw.email ?? '',
    nickname: raw.nickname ?? '',
    roles: (raw.roles ?? []).map((r) => r.name || r.code).join(', '),
    username: raw.username,
  });
}

onMounted(loadFormValues);

function pickAvatar() {
  if (uploading.value) return;
  fileInputRef.value?.click();
}

async function onAvatarChosen(event: Event) {
  const input = event.target as HTMLInputElement;
  const file = input.files?.[0];
  // 重置 input 以便下一次选择同名文件仍能触发 change
  input.value = '';
  if (!file) return;

  if (!/^image\/(png|jpe?g|webp|gif)$/i.test(file.type)) {
    message.error($t('page.profile.baseForm.avatarTypeError'));
    return;
  }
  if (file.size > 5 * 1024 * 1024) {
    message.error($t('page.profile.baseForm.avatarSizeError'));
    return;
  }

  uploading.value = true;
  try {
    const { url } = await uploadMediaApi(file);
    await updateMyProfileApi({ avatar: url });
    avatar.value = url;
    await authStore.fetchUserInfo();
    message.success($t('page.profile.baseForm.avatarUpdated'));
  } catch (error: any) {
    const detail =
      error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      $t('page.profile.baseForm.avatarUploadFailed');
    message.error(detail);
  } finally {
    uploading.value = false;
  }
}

async function handleSubmit(values: Record<string, any>) {
  if (submitting.value) return;
  submitting.value = true;
  try {
    const email = values.email?.trim() ?? '';
    const nickname = values.nickname?.trim() ?? '';
    const username = values.username?.trim() ?? '';
    const usernameChanged =
      username !== '' && username !== originalUsername.value;

    await updateMyProfileApi({
      email: email === '' ? null : email,
      nickname: nickname === '' ? null : nickname,
      // 仅在变化时下发，避免无意义触发后端唯一性校验
      ...(usernameChanged ? { username } : {}),
    });

    if (usernameChanged) {
      message.success($t('page.profile.baseForm.usernameUpdated'));
      await authStore.logout();
      return;
    }

    // 不变时刷新 store，让顶部导航等地方同步昵称/邮箱
    await authStore.fetchUserInfo();
    message.success($t('page.profile.baseForm.saveSuccess'));
  } catch (error: any) {
    const detail =
      error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      $t('page.profile.baseForm.saveFailed');
    message.error(detail);
  } finally {
    submitting.value = false;
  }
}
</script>
<template>
  <div>
    <div class="mb-6 flex items-center gap-4">
      <div
        class="group relative cursor-pointer"
        :class="{ 'pointer-events-none opacity-60': uploading }"
        @click="pickAvatar"
      >
        <VbenAvatar
          :src="avatar || preferences.app.defaultAvatar"
          class="size-20"
        />
        <div
          class="absolute inset-0 flex items-center justify-center rounded-full bg-black/45 text-xs text-white opacity-0 transition-opacity group-hover:opacity-100"
        >
          {{
            uploading
              ? $t('page.profile.baseForm.avatarUploading')
              : $t('page.profile.baseForm.avatarReplace')
          }}
        </div>
      </div>
      <div class="text-xs text-foreground/60">
        <div>{{ $t('page.profile.baseForm.avatarHint') }}</div>
        <div>{{ $t('page.profile.baseForm.avatarHint2') }}</div>
      </div>
      <input
        ref="fileInputRef"
        type="file"
        accept="image/png,image/jpeg,image/webp,image/gif"
        class="hidden"
        @change="onAvatarChosen"
      />
    </div>
    <ProfileBaseSetting
      ref="profileBaseSettingRef"
      :form-schema="formSchema"
      @submit="handleSubmit"
    />
  </div>
</template>
