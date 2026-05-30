<script lang="ts" setup>
import type {
  SiteConfigRaw,
  UpdateSiteConfigItemPayload,
} from '#/api/core/site-config';

import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { LockKeyhole, RotateCw, Settings } from '@vben/icons';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  Card as TCard,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  Select as TSelect,
  Switch as TSwitch,
  Tag as TTag,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { listSiteConfigsApi, updateSiteConfigsApi } from '#/api/core';
import { $t } from '#/locales';

defineOptions({ name: 'SiteConfig' });

const CONFIG_KEYS = {
  aliyunAccessKeyId: 'storage.aliyun_oss.access_key_id',
  aliyunAccessKeySecret: 'storage.aliyun_oss.access_key_secret',
  aliyunBucket: 'storage.aliyun_oss.bucket',
  aliyunDomain: 'storage.aliyun_oss.domain',
  aliyunEndpoint: 'storage.aliyun_oss.endpoint',
  copyright: 'site.copyright_text',
  icp: 'site.icp_record',
  localDir: 'storage.local.static_dir',
  localUrl: 'storage.local.static_url',
  storageType: 'storage.type',
  tencentBucket: 'storage.tencent_cos.bucket',
  tencentDomain: 'storage.tencent_cos.domain',
  tencentRegion: 'storage.tencent_cos.region',
  tencentSecretId: 'storage.tencent_cos.secret_id',
  tencentSecretKey: 'storage.tencent_cos.secret_key',
} as const;

interface SecretState {
  clear: boolean;
  hasValue: boolean;
  value: string;
}

interface SiteConfigFormState {
  aliyunAccessKeyId: SecretState;
  aliyunAccessKeySecret: SecretState;
  aliyunBucket: string;
  aliyunDomain: string;
  aliyunEndpoint: string;
  copyright: string;
  icp: string;
  localDir: string;
  localUrl: string;
  storageType: string;
  tencentBucket: string;
  tencentDomain: string;
  tencentRegion: string;
  tencentSecretId: SecretState;
  tencentSecretKey: SecretState;
}

const accessStore = useAccessStore();
const userStore = useUserStore();

const loading = ref(false);
const saving = ref(false);
const configs = ref<SiteConfigRaw[]>([]);

const form = reactive<SiteConfigFormState>({
  aliyunAccessKeyId: { clear: false, hasValue: false, value: '' },
  aliyunAccessKeySecret: { clear: false, hasValue: false, value: '' },
  aliyunBucket: '',
  aliyunDomain: '',
  aliyunEndpoint: '',
  copyright: '',
  icp: '',
  localDir: '',
  localUrl: '',
  storageType: 'local',
  tencentBucket: '',
  tencentDomain: '',
  tencentRegion: '',
  tencentSecretId: { clear: false, hasValue: false, value: '' },
  tencentSecretKey: { clear: false, hasValue: false, value: '' },
});

const storageOptions = computed(() => [
  { label: $t('page.site.configForm.storageLocal'), value: 'local' },
  { label: $t('page.site.configForm.storageTencentCos'), value: 'tencent_cos' },
  { label: $t('page.site.configForm.storageAliyunOss'), value: 'aliyun_oss' },
]);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canEdit = computed(
  () => accessStore.accessCodes.includes('site_config:update') || isSuper.value,
);

const activeStorageName = computed(() => {
  return (
    storageOptions.value.find((item) => item.value === form.storageType)?.label ??
    form.storageType
  );
});

function itemByKey(key: string): SiteConfigRaw | undefined {
  return configs.value.find((item) => item.configKey === key);
}

function valueFor(key: string, fallback = ''): string {
  return itemByKey(key)?.configValue ?? fallback;
}

function applySecret(target: SecretState, key: string) {
  const item = itemByKey(key);
  target.hasValue = !!item?.hasValue;
  target.value = '';
  target.clear = false;
}

function applyConfigs(rows: SiteConfigRaw[]) {
  configs.value = rows;
  form.copyright = valueFor(CONFIG_KEYS.copyright);
  form.icp = valueFor(CONFIG_KEYS.icp);
  form.storageType = valueFor(CONFIG_KEYS.storageType, 'local');
  form.localDir = valueFor(CONFIG_KEYS.localDir, 'static');
  form.localUrl = valueFor(CONFIG_KEYS.localUrl, '/static');
  form.tencentRegion = valueFor(CONFIG_KEYS.tencentRegion);
  form.tencentBucket = valueFor(CONFIG_KEYS.tencentBucket);
  form.tencentDomain = valueFor(CONFIG_KEYS.tencentDomain);
  form.aliyunBucket = valueFor(CONFIG_KEYS.aliyunBucket);
  form.aliyunEndpoint = valueFor(CONFIG_KEYS.aliyunEndpoint);
  form.aliyunDomain = valueFor(CONFIG_KEYS.aliyunDomain);
  applySecret(form.tencentSecretId, CONFIG_KEYS.tencentSecretId);
  applySecret(form.tencentSecretKey, CONFIG_KEYS.tencentSecretKey);
  applySecret(form.aliyunAccessKeyId, CONFIG_KEYS.aliyunAccessKeyId);
  applySecret(form.aliyunAccessKeySecret, CONFIG_KEYS.aliyunAccessKeySecret);
}

function extractError(error: any, fallback: string): string {
  return String(
    error?.response?.data?.err ??
      error?.response?.data?.msg ??
      error?.response?.data?.detail ??
      error?.err ??
      error?.msg ??
      error?.detail ??
      error?.message ??
      fallback,
  );
}

async function load() {
  loading.value = true;
  try {
    applyConfigs(await listSiteConfigsApi());
  } catch (error: any) {
    message.error(extractError(error, $t('page.site.configForm.loadFailed')));
  } finally {
    loading.value = false;
  }
}

function secretPayload(
  key: string,
  state: SecretState,
): UpdateSiteConfigItemPayload {
  return {
    clearSecret: state.clear,
    configKey: key,
    configValue: state.value.trim() || null,
  };
}

function buildPayload(): UpdateSiteConfigItemPayload[] {
  return [
    { configKey: CONFIG_KEYS.copyright, configValue: form.copyright.trim() || null },
    { configKey: CONFIG_KEYS.icp, configValue: form.icp.trim() || null },
    { configKey: CONFIG_KEYS.storageType, configValue: form.storageType },
    { configKey: CONFIG_KEYS.localDir, configValue: form.localDir.trim() || null },
    { configKey: CONFIG_KEYS.localUrl, configValue: form.localUrl.trim() || null },
    secretPayload(CONFIG_KEYS.tencentSecretId, form.tencentSecretId),
    secretPayload(CONFIG_KEYS.tencentSecretKey, form.tencentSecretKey),
    {
      configKey: CONFIG_KEYS.tencentRegion,
      configValue: form.tencentRegion.trim() || null,
    },
    {
      configKey: CONFIG_KEYS.tencentBucket,
      configValue: form.tencentBucket.trim() || null,
    },
    {
      configKey: CONFIG_KEYS.tencentDomain,
      configValue: form.tencentDomain.trim() || null,
    },
    secretPayload(CONFIG_KEYS.aliyunAccessKeyId, form.aliyunAccessKeyId),
    secretPayload(CONFIG_KEYS.aliyunAccessKeySecret, form.aliyunAccessKeySecret),
    {
      configKey: CONFIG_KEYS.aliyunBucket,
      configValue: form.aliyunBucket.trim() || null,
    },
    {
      configKey: CONFIG_KEYS.aliyunEndpoint,
      configValue: form.aliyunEndpoint.trim() || null,
    },
    {
      configKey: CONFIG_KEYS.aliyunDomain,
      configValue: form.aliyunDomain.trim() || null,
    },
  ];
}

function validate(): boolean {
  if (!form.storageType) {
    message.warning($t('page.site.configForm.storageTypeRequired'));
    return false;
  }
  if (form.storageType === 'local' && !form.localUrl.trim()) {
    message.warning($t('page.site.configForm.localUrlRequired'));
    return false;
  }
  return true;
}

async function handleSave() {
  if (saving.value) return;
  if (!canEdit.value) {
    message.warning($t('page.site.configForm.noEditPermission'));
    return;
  }
  if (!validate()) return;

  saving.value = true;
  try {
    const rows = await updateSiteConfigsApi({ items: buildPayload() });
    applyConfigs(rows);
    message.success($t('page.site.configForm.saveSuccess'));
  } catch (error: any) {
    message.error(extractError(error, $t('page.site.configForm.saveFailed')));
  } finally {
    saving.value = false;
  }
}

function secretStatus(state: SecretState): string {
  if (state.clear) return $t('page.site.configForm.secretWillClear');
  if (state.value.trim()) return $t('page.site.configForm.secretWillUpdate');
  return state.hasValue
    ? $t('page.site.configForm.secretConfigured')
    : $t('page.site.configForm.secretNotConfigured');
}

function handleShortcutKeydown(event: KeyboardEvent) {
  const isSaveShortcut =
    (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's';

  if (!isSaveShortcut) return;

  event.preventDefault();
  if (event.repeat) return;

  void handleSave();
}

onMounted(() => {
  void load();
  window.addEventListener('keydown', handleShortcutKeydown);
});

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleShortcutKeydown);
});
</script>

<template>
  <Page :title="$t('page.site.config')">
    <div class="flex flex-col gap-4 pb-20">
      <TCard :bordered="false" :title="$t('page.site.configForm.publicFooter')">
        <TForm :data="form" label-align="top">
          <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
            <TFormItem
              :label="$t('page.site.configForm.copyright')"
              name="copyright"
            >
              <TInput
                v-model="form.copyright"
                :disabled="!canEdit"
                :placeholder="$t('page.site.configForm.copyrightPlaceholder')"
              />
            </TFormItem>
            <TFormItem :label="$t('page.site.configForm.icp')" name="icp">
              <TInput
                v-model="form.icp"
                :disabled="!canEdit"
                :placeholder="$t('page.site.configForm.icpPlaceholder')"
              />
            </TFormItem>
          </div>
        </TForm>
      </TCard>

      <TCard :bordered="false" :title="$t('page.site.configForm.storageBackend')">
        <template #actions>
          <TTag theme="primary" variant="light">
            {{ activeStorageName }}
          </TTag>
        </template>

        <TForm :data="form" label-align="top">
          <TFormItem
            :label="$t('page.site.configForm.storageType')"
            name="storageType"
          >
            <TSelect
              v-model="form.storageType"
              :disabled="!canEdit"
              :options="storageOptions"
            />
          </TFormItem>
        </TForm>
      </TCard>

      <TCard
        :bordered="false"
        :class="{ 'ring-primary ring-1': form.storageType === 'local' }"
        :title="$t('page.site.configForm.localStorage')"
      >
        <TForm :data="form" label-align="top">
          <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
            <TFormItem
              :label="$t('page.site.configForm.localDir')"
              name="localDir"
            >
              <TInput
                v-model="form.localDir"
                :disabled="!canEdit"
                placeholder="static"
              />
            </TFormItem>
            <TFormItem
              :label="$t('page.site.configForm.localUrl')"
              name="localUrl"
            >
              <TInput
                v-model="form.localUrl"
                :disabled="!canEdit"
                placeholder="/static"
              />
            </TFormItem>
          </div>
        </TForm>
      </TCard>

      <TCard
        :bordered="false"
        :class="{ 'ring-primary ring-1': form.storageType === 'tencent_cos' }"
        :title="$t('page.site.configForm.tencentCos')"
      >
        <TForm :data="form" label-align="top">
          <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
            <TFormItem
              :label="$t('page.site.configForm.secretId')"
              name="tencentSecretId"
            >
              <div class="flex flex-col gap-2">
                <TInput
                  v-model="form.tencentSecretId.value"
                  :disabled="!canEdit || form.tencentSecretId.clear"
                  :placeholder="$t('page.site.configForm.secretPlaceholder')"
                  type="password"
                />
                <div class="flex min-h-7 flex-wrap items-center gap-2">
                  <TTag
                    :theme="
                      form.tencentSecretId.clear
                        ? 'warning'
                        : form.tencentSecretId.hasValue
                          ? 'success'
                          : 'default'
                    "
                    size="small"
                    variant="light"
                  >
                    {{ secretStatus(form.tencentSecretId) }}
                  </TTag>
                  <label
                    v-if="canEdit"
                    class="text-muted-foreground flex items-center gap-2 text-xs"
                  >
                    <TSwitch v-model="form.tencentSecretId.clear" size="small" />
                    {{ $t('page.site.configForm.clearSecret') }}
                  </label>
                </div>
              </div>
            </TFormItem>
            <TFormItem
              :label="$t('page.site.configForm.secretKey')"
              name="tencentSecretKey"
            >
              <div class="flex flex-col gap-2">
                <TInput
                  v-model="form.tencentSecretKey.value"
                  :disabled="!canEdit || form.tencentSecretKey.clear"
                  :placeholder="$t('page.site.configForm.secretPlaceholder')"
                  type="password"
                />
                <div class="flex min-h-7 flex-wrap items-center gap-2">
                  <TTag
                    :theme="
                      form.tencentSecretKey.clear
                        ? 'warning'
                        : form.tencentSecretKey.hasValue
                          ? 'success'
                          : 'default'
                    "
                    size="small"
                    variant="light"
                  >
                    {{ secretStatus(form.tencentSecretKey) }}
                  </TTag>
                  <label
                    v-if="canEdit"
                    class="text-muted-foreground flex items-center gap-2 text-xs"
                  >
                    <TSwitch v-model="form.tencentSecretKey.clear" size="small" />
                    {{ $t('page.site.configForm.clearSecret') }}
                  </label>
                </div>
              </div>
            </TFormItem>
            <TFormItem :label="$t('page.site.configForm.region')" name="tencentRegion">
              <TInput
                v-model="form.tencentRegion"
                :disabled="!canEdit"
                placeholder="ap-guangzhou"
              />
            </TFormItem>
            <TFormItem :label="$t('page.site.configForm.bucket')" name="tencentBucket">
              <TInput
                v-model="form.tencentBucket"
                :disabled="!canEdit"
                placeholder="bucket-appid"
              />
            </TFormItem>
            <TFormItem
              class="md:col-span-2"
              :label="$t('page.site.configForm.domain')"
              name="tencentDomain"
            >
              <TInput
                v-model="form.tencentDomain"
                :disabled="!canEdit"
                placeholder="https://cdn.example.com"
              />
            </TFormItem>
          </div>
        </TForm>
      </TCard>

      <TCard
        :bordered="false"
        :class="{ 'ring-primary ring-1': form.storageType === 'aliyun_oss' }"
        :title="$t('page.site.configForm.aliyunOss')"
      >
        <TForm :data="form" label-align="top">
          <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
            <TFormItem
              :label="$t('page.site.configForm.accessKeyId')"
              name="aliyunAccessKeyId"
            >
              <div class="flex flex-col gap-2">
                <TInput
                  v-model="form.aliyunAccessKeyId.value"
                  :disabled="!canEdit || form.aliyunAccessKeyId.clear"
                  :placeholder="$t('page.site.configForm.secretPlaceholder')"
                  type="password"
                />
                <div class="flex min-h-7 flex-wrap items-center gap-2">
                  <TTag
                    :theme="
                      form.aliyunAccessKeyId.clear
                        ? 'warning'
                        : form.aliyunAccessKeyId.hasValue
                          ? 'success'
                          : 'default'
                    "
                    size="small"
                    variant="light"
                  >
                    {{ secretStatus(form.aliyunAccessKeyId) }}
                  </TTag>
                  <label
                    v-if="canEdit"
                    class="text-muted-foreground flex items-center gap-2 text-xs"
                  >
                    <TSwitch v-model="form.aliyunAccessKeyId.clear" size="small" />
                    {{ $t('page.site.configForm.clearSecret') }}
                  </label>
                </div>
              </div>
            </TFormItem>
            <TFormItem
              :label="$t('page.site.configForm.accessKeySecret')"
              name="aliyunAccessKeySecret"
            >
              <div class="flex flex-col gap-2">
                <TInput
                  v-model="form.aliyunAccessKeySecret.value"
                  :disabled="!canEdit || form.aliyunAccessKeySecret.clear"
                  :placeholder="$t('page.site.configForm.secretPlaceholder')"
                  type="password"
                />
                <div class="flex min-h-7 flex-wrap items-center gap-2">
                  <TTag
                    :theme="
                      form.aliyunAccessKeySecret.clear
                        ? 'warning'
                        : form.aliyunAccessKeySecret.hasValue
                          ? 'success'
                          : 'default'
                    "
                    size="small"
                    variant="light"
                  >
                    {{ secretStatus(form.aliyunAccessKeySecret) }}
                  </TTag>
                  <label
                    v-if="canEdit"
                    class="text-muted-foreground flex items-center gap-2 text-xs"
                  >
                    <TSwitch
                      v-model="form.aliyunAccessKeySecret.clear"
                      size="small"
                    />
                    {{ $t('page.site.configForm.clearSecret') }}
                  </label>
                </div>
              </div>
            </TFormItem>
            <TFormItem :label="$t('page.site.configForm.bucket')" name="aliyunBucket">
              <TInput
                v-model="form.aliyunBucket"
                :disabled="!canEdit"
                placeholder="bucket-name"
              />
            </TFormItem>
            <TFormItem
              :label="$t('page.site.configForm.endpoint')"
              name="aliyunEndpoint"
            >
              <TInput
                v-model="form.aliyunEndpoint"
                :disabled="!canEdit"
                placeholder="oss-cn-hangzhou.aliyuncs.com"
              />
            </TFormItem>
            <TFormItem
              class="md:col-span-2"
              :label="$t('page.site.configForm.domain')"
              name="aliyunDomain"
            >
              <TInput
                v-model="form.aliyunDomain"
                :disabled="!canEdit"
                placeholder="https://cdn.example.com"
              />
            </TFormItem>
          </div>
        </TForm>
      </TCard>

      <div
        class="bg-background sticky bottom-0 -mx-4 flex flex-col gap-2 border-t px-4 py-3 sm:flex-row sm:items-center sm:justify-end"
      >
        <div
          v-if="!canEdit"
          class="text-muted-foreground mr-auto flex items-center gap-2 text-sm"
        >
          <LockKeyhole class="size-4" />
          {{ $t('page.site.configForm.noEditPermission') }}
        </div>
        <TButton :loading="loading" variant="outline" @click="load">
          <template #icon>
            <RotateCw class="size-4" />
          </template>
          {{ $t('page.site.configForm.reload') }}
        </TButton>
        <TButton
          :disabled="!canEdit"
          :loading="saving"
          theme="primary"
          @click="handleSave"
        >
          <template #icon>
            <Settings class="size-4" />
          </template>
          {{ $t('page.site.configForm.save') }}
        </TButton>
      </div>
    </div>
  </Page>
</template>
