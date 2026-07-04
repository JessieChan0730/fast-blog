<script lang="ts" setup>
import type { PrimaryTableCol } from 'tdesign-vue-next';

import type {
  CategoryRaw,
  CreatePhotoPayload,
  PhotoAdminRaw,
  PhotoTagRefRaw,
  TagRaw,
  UpdatePhotoPayload,
} from '#/api/core';

import { computed, onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  DatePicker as TDatePicker,
  Drawer as TDrawer,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  InputNumber as TInputNumber,
  Option as TOption,
  Popconfirm as TPopconfirm,
  PrimaryTable as TPrimaryTable,
  Select as TSelect,
  Switch as TSwitch,
  Tag as TTag,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createPhotoApi,
  deletePhotoApi,
  listCategoriesApi,
  listPhotosAdminApi,
  listTagsApi,
  updatePhotoApi,
  uploadMediaApi,
} from '#/api/core';
import PreviewImage from '#/components/preview-image/index.vue';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

defineOptions({ name: 'PhotosManagement' });

const accessStore = useAccessStore();
const userStore = useUserStore();

const items = ref<PhotoAdminRaw[]>([]);
const total = ref(0);
const page = ref(1);
const pageSize = ref(20);
const loading = ref(false);
const saving = ref(false);
const uploading = ref(false);
const drawerVisible = ref(false);
const editing = ref<null | PhotoAdminRaw>(null);
const keyword = ref('');
const categoryFilter = ref<number | undefined>(undefined);
const visibilityFilter = ref<'' | 'hidden' | 'visible'>('');

const categoryOptions = ref<CategoryRaw[]>([]);
const tagOptions = ref<TagRaw[]>([]);

const fileInputRef = ref<HTMLInputElement | null>(null);

interface PhotoFormState {
  categoryId: number | undefined;
  description: string;
  height: null | number;
  images: PhotoFormImage[];
  imageUrl: string;
  isVisible: boolean;
  location: string;
  mimeType: null | string;
  sizeBytes: null | number;
  sort: number;
  tagIds: number[];
  takenAt: string;
  thumbnailUrl: string;
  title: string;
  width: null | number;
}

interface PhotoFormImage {
  height: null | number;
  imageUrl: string;
  mimeType: null | string;
  sizeBytes: null | number;
  sort: number;
  thumbnailUrl: string;
  width: null | number;
}

function blankForm(): PhotoFormState {
  return {
    categoryId: undefined,
    description: '',
    height: null,
    images: [],
    imageUrl: '',
    isVisible: true,
    location: '',
    mimeType: null,
    sizeBytes: null,
    sort: 0,
    tagIds: [],
    takenAt: '',
    thumbnailUrl: '',
    title: '',
    width: null,
  };
}

const form = reactive<PhotoFormState>(blankForm());

const isSuper = computed(() => userStore.userRoles.includes('super'));

const canCreate = computed(
  () => accessStore.accessCodes.includes('photo:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('photo:update') || isSuper.value,
);
const canDelete = computed(
  () => accessStore.accessCodes.includes('photo:delete') || isSuper.value,
);

const categoryFilterOptions = computed(() => [
  {
    label: $t('page.photos.photoForm.categoryFilterAll'),
    value: undefined as number | undefined,
  },
  ...categoryOptions.value.map((c) => ({ label: c.name, value: c.id })),
]);

const visibilityFilterOptions = computed(() => [
  { label: $t('page.photos.photoForm.visibilityAll'), value: '' },
  { label: $t('page.photos.photoForm.visibilityVisible'), value: 'visible' },
  { label: $t('page.photos.photoForm.visibilityHidden'), value: 'hidden' },
]);

const tagSelectOptions = computed(() =>
  tagOptions.value.map((tag) => ({ label: tag.name, value: tag.id })),
);

const columns: PrimaryTableCol[] = [
  {
    colKey: 'thumbnail',
    title: $t('page.photos.photoForm.columnThumbnail'),
    width: 100,
  },
  {
    colKey: 'title',
    minWidth: 200,
    title: $t('page.photos.photoForm.columnTitle'),
  },
  {
    colKey: 'category',
    title: $t('page.photos.photoForm.columnCategory'),
    width: 140,
  },
  {
    colKey: 'tags',
    minWidth: 180,
    title: $t('page.photos.photoForm.columnTags'),
  },
  {
    colKey: 'is_visible',
    title: $t('page.photos.photoForm.columnVisible'),
    width: 90,
  },
  {
    align: 'left',
    colKey: 'sort',
    title: $t('page.photos.photoForm.columnSort'),
    width: 80,
  },
  {
    colKey: 'created_at',
    title: $t('page.photos.photoForm.columnCreatedAt'),
    width: 170,
  },
  {
    colKey: 'actions',
    fixed: 'right',
    title: $t('page.photos.photoForm.columnActions'),
    width: 130,
  },
];

function formatDate(value: null | string): string {
  if (!value) return '';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleString();
}

function tagDisplay(tags: PhotoTagRefRaw[]): PhotoTagRefRaw[] {
  return tags ?? [];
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
    const params = {
      categoryId: categoryFilter.value ?? null,
      isVisible:
        visibilityFilter.value === ''
          ? null
          : visibilityFilter.value === 'visible',
      page: page.value,
      pageSize: pageSize.value,
      q: keyword.value.trim() || null,
    };
    const data = await listPhotosAdminApi(params);
    items.value = data.list ?? [];
    total.value = data.total ?? 0;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.photos.photoForm.empty')),
    );
  } finally {
    loading.value = false;
  }
}

async function loadCategories() {
  try {
    categoryOptions.value = await listCategoriesApi('photo');
  } catch {
    categoryOptions.value = [];
  }
}

async function loadTags() {
  try {
    tagOptions.value = await listTagsApi();
  } catch {
    tagOptions.value = [];
  }
}

function normalizeRowImages(row: PhotoAdminRaw): PhotoFormImage[] {
  const images =
    Array.isArray(row.images) && row.images.length > 0
      ? row.images
      : row.image_url
        ? [
            {
              height: row.height,
              image_url: row.image_url,
              mime_type: row.mime_type,
              size_bytes: row.size_bytes,
              sort: 0,
              thumbnail_url: row.thumbnail_url,
              width: row.width,
            },
          ]
        : [];

  return images
    .slice()
    .sort((a, b) => (a.sort ?? 0) - (b.sort ?? 0))
    .map((image, index) => ({
      height: image.height ?? null,
      imageUrl: image.image_url,
      mimeType: image.mime_type ?? null,
      sizeBytes: image.size_bytes ?? null,
      sort: index,
      thumbnailUrl: image.thumbnail_url ?? '',
      width: image.width ?? null,
    }));
}

function normalizeImageSorts() {
  form.images.forEach((image, index) => {
    image.sort = index;
  });
}

function syncCoverFields() {
  normalizeImageSorts();
  const cover = form.images[0];
  form.imageUrl = cover?.imageUrl ?? '';
  form.thumbnailUrl = cover?.thumbnailUrl ?? '';
  form.width = cover?.width ?? null;
  form.height = cover?.height ?? null;
  form.sizeBytes = cover?.sizeBytes ?? null;
  form.mimeType = cover?.mimeType ?? null;
}

function resetForm(row?: PhotoAdminRaw) {
  if (!row) {
    Object.assign(form, blankForm());
    return;
  }
  form.categoryId = row.category_id ?? undefined;
  form.description = row.description ?? '';
  form.images = normalizeRowImages(row);
  syncCoverFields();
  form.isVisible = row.is_visible ?? true;
  form.location = row.location ?? '';
  form.sort = row.sort ?? 0;
  form.tagIds = (row.tags ?? []).map((t) => t.id);
  form.takenAt = row.taken_at ?? '';
  form.title = row.title ?? '';
}

function openCreate() {
  editing.value = null;
  resetForm();
  drawerVisible.value = true;
}

function openEdit(row: PhotoAdminRaw) {
  editing.value = row;
  resetForm(row);
  drawerVisible.value = true;
}

function closeDrawer() {
  drawerVisible.value = false;
}

function pickFile() {
  if (uploading.value) return;
  fileInputRef.value?.click();
}

async function onFileChosen(event: Event) {
  const input = event.target as HTMLInputElement;
  const files = Array.from(input.files ?? []);
  input.value = '';
  if (files.length === 0) return;

  if (files.some((file) => !/^image\/(png|jpe?g|webp|gif)$/i.test(file.type))) {
    message.error($t('page.photos.photoForm.imageTypeError'));
    return;
  }
  if (files.some((file) => file.size > 5 * 1024 * 1024)) {
    message.error($t('page.photos.photoForm.imageSizeError'));
    return;
  }

  uploading.value = true;
  try {
    for (const file of files) {
      const result = await uploadMediaApi(file);
      form.images.push({
        height: null,
        imageUrl: result.url,
        mimeType: result.mime_type ?? null,
        sizeBytes: result.size_bytes ?? null,
        sort: form.images.length,
        thumbnailUrl: '',
        width: null,
      });
    }
    syncCoverFields();
    // 不强制覆盖 thumbnail，让后续接入图床时再决定。
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.photos.photoForm.imageUploadFailed')),
    );
  } finally {
    uploading.value = false;
  }
}

function validate(): boolean {
  if (form.images.length === 0 || !form.images[0]?.imageUrl.trim()) {
    message.warning($t('page.photos.photoForm.imageRequired'));
    return false;
  }
  if (!form.title.trim()) {
    message.warning($t('page.photos.photoForm.titleRequired'));
    return false;
  }
  return true;
}

function removeImage(index: number) {
  form.images.splice(index, 1);
  syncCoverFields();
}

function moveImage(index: number, direction: -1 | 1) {
  const nextIndex = index + direction;
  if (nextIndex < 0 || nextIndex >= form.images.length) return;
  const [image] = form.images.splice(index, 1);
  if (!image) return;
  form.images.splice(nextIndex, 0, image);
  syncCoverFields();
}

function buildImagePayloads() {
  normalizeImageSorts();
  return form.images.map((image) => ({
    height: image.height ?? null,
    image_url: image.imageUrl.trim(),
    mime_type: image.mimeType ?? null,
    size_bytes: image.sizeBytes ?? null,
    sort: image.sort,
    thumbnail_url: image.thumbnailUrl.trim() || null,
    width: image.width ?? null,
  }));
}

function buildCreatePayload(): CreatePhotoPayload {
  const images = buildImagePayloads();
  const cover = images[0];
  return {
    category_id: form.categoryId ?? null,
    description: form.description.trim() || null,
    height: cover?.height ?? null,
    image_url: cover?.image_url ?? '',
    images,
    is_visible: form.isVisible,
    location: form.location.trim() || null,
    mime_type: cover?.mime_type ?? null,
    size_bytes: cover?.size_bytes ?? null,
    sort: Number.isFinite(form.sort) ? Number(form.sort) : 0,
    tag_ids: [...form.tagIds],
    taken_at: form.takenAt || null,
    thumbnail_url: cover?.thumbnail_url ?? null,
    title: form.title.trim(),
    width: cover?.width ?? null,
  };
}

function buildUpdatePayload(): UpdatePhotoPayload {
  const images = buildImagePayloads();
  const cover = images[0];
  return {
    category_id: form.categoryId ?? null,
    description: form.description.trim() || null,
    height: cover?.height ?? null,
    image_url: cover?.image_url ?? '',
    images,
    is_visible: form.isVisible,
    location: form.location.trim() || null,
    mime_type: cover?.mime_type ?? null,
    size_bytes: cover?.size_bytes ?? null,
    sort: Number.isFinite(form.sort) ? Number(form.sort) : 0,
    tag_ids: [...form.tagIds],
    taken_at: form.takenAt || null,
    thumbnail_url: cover?.thumbnail_url ?? null,
    title: form.title.trim(),
    width: cover?.width ?? null,
  };
}

async function handleSave() {
  if (!validate()) return;
  saving.value = true;
  try {
    if (editing.value) {
      await updatePhotoApi(editing.value.id, buildUpdatePayload());
      message.success($t('page.photos.photoForm.updateSuccess'));
    } else {
      await createPhotoApi(buildCreatePayload());
      message.success($t('page.photos.photoForm.createSuccess'));
    }
    drawerVisible.value = false;
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.photos.photoForm.empty')),
    );
  } finally {
    saving.value = false;
  }
}

async function handleDelete(row: PhotoAdminRaw) {
  try {
    await deletePhotoApi(row.id);
    message.success($t('page.photos.photoForm.deleteSuccess'));
    // 删完当前页只剩它自己时回退一页，避免空页
    if (items.value.length === 1 && page.value > 1) {
      page.value -= 1;
    }
    await load();
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.photos.photoForm.empty')),
    );
  }
}

function handlePageChange(info: { current: number; pageSize: number }) {
  page.value = info.current;
  pageSize.value = info.pageSize;
  load();
}

function handleFilterChange() {
  page.value = 1;
  load();
}

onMounted(() => {
  loadCategories();
  loadTags();
  load();
});
</script>

<template>
  <Page :title="$t('page.photos.title')">
    <div class="mb-3 flex flex-wrap items-center justify-between gap-3">
      <div class="flex flex-nowrap items-center gap-2">
        <span class="text-muted-foreground whitespace-nowrap text-sm">
          {{ $t('page.photos.photoForm.searchLabel') }}
        </span>
        <TInput
          v-model="keyword"
          :placeholder="$t('page.photos.photoForm.searchPlaceholder')"
          class="w-48"
          clearable
          @blur="handleFilterChange"
          @clear="handleFilterChange"
          @enter="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.photos.photoForm.categoryFilterLabel') }}
        </span>
        <TSelect
          v-model="categoryFilter"
          :options="categoryFilterOptions"
          class="w-32"
          @change="handleFilterChange"
        />
        <span class="text-muted-foreground ml-2 whitespace-nowrap text-sm">
          {{ $t('page.photos.photoForm.visibilityFilterLabel') }}
        </span>
        <TSelect
          v-model="visibilityFilter"
          :options="visibilityFilterOptions"
          class="w-28"
          @change="handleFilterChange"
        />
      </div>
      <div class="flex items-center gap-2">
        <TButton theme="primary" variant="outline" @click="load">
          {{ $t('page.photos.photoForm.reload') }}
        </TButton>
        <TButton v-if="canCreate" theme="primary" @click="openCreate">
          {{ $t('page.photos.photoForm.create') }}
        </TButton>
      </div>
    </div>

    <TPrimaryTable
      :columns="columns"
      :data="items"
      :loading="loading"
      :pagination="{
        current: page,
        pageSize,
        showJumper: true,
        showPageSize: true,
        total,
      }"
      row-key="id"
      vertical-align="middle"
      @page-change="handlePageChange"
    >
      <template #thumbnail="{ row }">
        <div class="flex items-center">
          <PreviewImage
            v-if="row && row.image_url"
            :alt="row.title"
            :src="row.image_url"
            :thumb="row.thumbnail_url || row.image_url"
            class="size-12 rounded object-cover"
          />
          <span v-else class="text-muted-foreground text-xs">—</span>
        </div>
      </template>

      <template #title="{ row }">
        <div class="flex flex-col justify-center">
          <span class="font-medium">{{ row?.title }}</span>
          <div
            v-if="row?.description"
            class="text-muted-foreground mt-0.5 line-clamp-1 text-xs"
          >
            {{ row.description }}
          </div>
        </div>
      </template>

      <template #category="{ row }">
        <TTag
          v-if="row?.category"
          size="small"
          theme="primary"
          variant="light"
        >
          {{ row.category.name }}
        </TTag>
        <span v-else class="text-muted-foreground text-xs">
          {{ $t('page.photos.photoForm.uncategorized') }}
        </span>
      </template>

      <template #tags="{ row }">
        <div v-if="row" class="flex flex-wrap items-center gap-1">
          <TTag
            v-for="tag in tagDisplay(row.tags)"
            :key="tag.id"
            :style="
              tag.color ? { borderColor: tag.color, color: tag.color } : {}
            "
            size="small"
            variant="outline"
          >
            {{ tag.name }}
          </TTag>
          <span
            v-if="tagDisplay(row.tags).length === 0"
            class="text-muted-foreground text-xs"
          >
            {{ $t('page.photos.photoForm.tagsEmpty') }}
          </span>
        </div>
      </template>

      <template #is_visible="{ row }">
        <TTag
          v-if="row"
          :theme="row.is_visible ? 'success' : 'default'"
          size="small"
          variant="light"
        >
          {{
            row.is_visible
              ? $t('page.photos.photoForm.visibilityVisible')
              : $t('page.photos.photoForm.visibilityHidden')
          }}
        </TTag>
      </template>

      <template #sort="{ row }">
        <span class="font-mono text-sm">{{ row?.sort ?? 0 }}</span>
      </template>

      <template #created_at="{ row }">
        {{ formatDate(row?.created_at ?? '') }}
      </template>

      <template #actions="{ row }">
        <div v-if="row" class="flex items-center gap-2">
          <TButton
            v-if="canUpdate"
            size="small"
            theme="primary"
            variant="text"
            @click="openEdit(row)"
          >
            {{ $t('page.photos.photoForm.edit') }}
          </TButton>
          <TPopconfirm
            v-if="canDelete"
            :content="$t('page.photos.photoForm.deleteConfirm', [row.title])"
            theme="danger"
            @confirm="handleDelete(row)"
          >
            <TButton size="small" theme="danger" variant="text">
              {{ $t('page.photos.photoForm.delete') }}
            </TButton>
          </TPopconfirm>
        </div>
      </template>
    </TPrimaryTable>

    <TDrawer
      :cancel-btn="$t('page.photos.photoForm.cancel')"
      :close-on-overlay-click="false"
      :confirm-btn="{
        content: $t('page.photos.photoForm.save'),
        loading: saving,
        theme: 'primary',
      }"
      :header="
        editing
          ? $t('page.photos.photoForm.editHeader', [editing.title])
          : $t('page.photos.photoForm.createHeader')
      "
      :visible="drawerVisible"
      size="640px"
      @cancel="closeDrawer"
      @close="closeDrawer"
      @confirm="handleSave"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="image">
          <template #label>
            <span>
              {{ $t('page.photos.photoForm.fieldImage') }}<RequiredMark />
            </span>
          </template>
          <div class="flex flex-col gap-3">
            <div
              v-if="form.images.length"
              class="grid grid-cols-2 gap-3 sm:grid-cols-3"
            >
              <div
                v-for="(image, index) in form.images"
                :key="`${image.imageUrl}-${index}`"
                class="border-border relative overflow-hidden rounded border"
              >
                <div class="h-32 w-full overflow-hidden">
                  <PreviewImage
                    :src="image.imageUrl"
                    :thumb="image.thumbnailUrl || image.imageUrl"
                    alt="preview"
                    class="size-full object-cover"
                  />
                </div>
                <div
                  v-if="index === 0"
                  class="absolute left-2 top-2 rounded bg-black/60 px-2 py-0.5 text-xs text-white"
                >
                  #1
                </div>
                <div class="flex items-center justify-between gap-1 p-2">
                  <div class="flex items-center gap-1">
                    <TButton
                      :disabled="index === 0"
                      size="small"
                      variant="outline"
                      @click="moveImage(index, -1)"
                    >
                      ↑
                    </TButton>
                    <TButton
                      :disabled="index === form.images.length - 1"
                      size="small"
                      variant="outline"
                      @click="moveImage(index, 1)"
                    >
                      ↓
                    </TButton>
                  </div>
                  <TButton
                    size="small"
                    theme="danger"
                    variant="text"
                    @click="removeImage(index)"
                  >
                    {{ $t('page.photos.photoForm.delete') }}
                  </TButton>
                </div>
              </div>
            </div>
            <div
              class="border-border bg-muted/40 hover:border-primary group relative flex h-28 w-full max-w-md cursor-pointer items-center justify-center overflow-hidden rounded border border-dashed"
              @click="pickFile"
            >
              <span class="text-muted-foreground text-sm">
                {{
                  uploading
                    ? $t('page.photos.photoForm.imageUploading')
                    : $t('page.photos.photoForm.imagePick')
                }}
              </span>
            </div>
            <span class="text-muted-foreground text-xs">
              {{ $t('page.photos.photoForm.imageUploadHint') }}
            </span>
            <input
              ref="fileInputRef"
              accept="image/png,image/jpeg,image/webp,image/gif"
              class="hidden"
              multiple
              type="file"
              @change="onFileChosen"
            />
          </div>
        </TFormItem>

        <TFormItem name="title">
          <template #label>
            <span>
              {{ $t('page.photos.photoForm.fieldTitle') }}<RequiredMark />
            </span>
          </template>
          <TInput
            v-model="form.title"
            :placeholder="$t('page.photos.photoForm.titlePlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.photos.photoForm.fieldDescription')"
          name="description"
        >
          <TTextarea
            v-model="form.description"
            :autosize="{ maxRows: 6, minRows: 2 }"
            :placeholder="$t('page.photos.photoForm.descriptionPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.photos.photoForm.fieldCategory')"
          name="category"
        >
          <TSelect
            v-model="form.categoryId"
            :placeholder="$t('page.photos.photoForm.categoryPlaceholder')"
            clearable
          >
            <TOption
              v-for="opt in categoryOptions"
              :key="opt.id"
              :label="opt.name"
              :value="opt.id"
            />
          </TSelect>
          <div
            v-if="categoryOptions.length === 0"
            class="text-muted-foreground mt-1 text-xs"
          >
            {{ $t('page.photos.photoForm.categoryEmptyHint') }}
          </div>
        </TFormItem>

        <TFormItem :label="$t('page.photos.photoForm.fieldTags')" name="tags">
          <TSelect
            v-model="form.tagIds"
            :options="tagSelectOptions"
            :placeholder="$t('page.photos.photoForm.tagsPlaceholder')"
            filterable
            multiple
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.photos.photoForm.fieldLocation')"
          name="location"
        >
          <TInput
            v-model="form.location"
            :placeholder="$t('page.photos.photoForm.locationPlaceholder')"
          />
        </TFormItem>

        <TFormItem
          :label="$t('page.photos.photoForm.fieldTakenAt')"
          name="takenAt"
        >
          <TDatePicker
            v-model="form.takenAt"
            :placeholder="$t('page.photos.photoForm.takenAtPlaceholder')"
            allow-input
            clearable
            enable-time-picker
            value-type="YYYY-MM-DD HH:mm:ss"
          />
        </TFormItem>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
          <TFormItem name="isVisible">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>{{ $t('page.photos.photoForm.fieldVisible') }}</span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.photos.photoForm.visibleHint') }}
                </span>
              </span>
            </template>
            <TSwitch v-model="form.isVisible" />
          </TFormItem>

          <TFormItem name="sort">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>{{ $t('page.photos.photoForm.fieldSort') }}</span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.photos.photoForm.sortHint') }}
                </span>
              </span>
            </template>
            <TInputNumber v-model="form.sort" :min="0" theme="column" />
          </TFormItem>
        </div>
      </TForm>
    </TDrawer>
  </Page>
</template>
