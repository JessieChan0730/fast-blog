<script lang="ts" setup>
import type {
  BlogAdminRaw,
  CategoryRaw,
  CreateBlogPayload,
  TagRaw,
  UpdateBlogPayload,
} from '#/api/core';

import {
  computed,
  onBeforeUnmount,
  onMounted,
  reactive,
  ref,
  watch,
} from 'vue';
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router';

import { usePreferences } from '@vben/preferences';
import { useAccessStore, useUserStore } from '@vben/stores';

import {
  Button as TButton,
  DatePicker as TDatePicker,
  Form as TForm,
  FormItem as TFormItem,
  Input as TInput,
  Option as TOption,
  Select as TSelect,
  Switch as TSwitch,
  Textarea as TTextarea,
} from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import {
  createBlogApi,
  getBlogAdminApi,
  listCategoriesApi,
  listTagsApi,
  updateBlogApi,
} from '#/api/core';
import RequiredMark from '#/components/required-mark/index.vue';
import { $t } from '#/locales';

import { MdEditor } from 'md-editor-v3';

import 'md-editor-v3/lib/style.css';

defineOptions({ name: 'ContentArticleEdit' });

const route = useRoute();
const router = useRouter();
const accessStore = useAccessStore();
const userStore = useUserStore();
const preferences = usePreferences();

const STATUS_DRAFT = 'draft';
const STATUS_PUBLISHED = 'published';
const STATUS_ARCHIVED = 'archived';

interface ArticleFormState {
  allowComment: boolean;
  categoryId: number | undefined;
  content: string;
  isFeatured: boolean;
  isPinned: boolean;
  publishedAt: string;
  slug: string;
  status: string;
  summary: string;
  tagIds: number[];
  title: string;
}

function blankForm(): ArticleFormState {
  return {
    allowComment: true,
    categoryId: undefined,
    content: '',
    isFeatured: false,
    isPinned: false,
    publishedAt: '',
    slug: '',
    status: STATUS_DRAFT,
    summary: '',
    tagIds: [],
    title: '',
  };
}

const form = reactive<ArticleFormState>(blankForm());
const editing = ref<BlogAdminRaw | null>(null);
const loading = ref(false);
const saving = ref(false);
const dirty = ref(false);
let initializing = false;

const categoryOptions = ref<CategoryRaw[]>([]);
const tagOptions = ref<TagRaw[]>([]);

const editorLanguage = computed(() =>
  preferences.locale.value === 'en-US' ? 'en-US' : 'zh-CN',
);

const editorTheme = computed(() => preferences.theme.value);

const isSuper = computed(() => userStore.userRoles.includes('super'));
const canCreate = computed(
  () => accessStore.accessCodes.includes('article:create') || isSuper.value,
);
const canUpdate = computed(
  () => accessStore.accessCodes.includes('article:update') || isSuper.value,
);

const editingId = computed(() => {
  const raw = route.params.id;
  if (raw === undefined || raw === '') return null;
  const id = Number(Array.isArray(raw) ? raw[0] : raw);
  return Number.isFinite(id) ? id : null;
});

const isEditMode = computed(() => editingId.value !== null);

const canSave = computed(() =>
  isEditMode.value ? canUpdate.value : canCreate.value,
);

const headerTitle = computed(() => {
  if (!isEditMode.value)
    return $t('page.content.articleForm.createHeader');
  const title =
    editing.value?.title || $t('page.content.articleForm.untitled');
  return $t('page.content.articleForm.editHeader', [title]);
});

const tagSelectOptions = computed(() =>
  tagOptions.value.map((tag) => ({ label: tag.name, value: tag.id })),
);

const statusOptions = computed(() => [
  { label: $t('page.content.articleForm.statusDraft'), value: STATUS_DRAFT },
  {
    label: $t('page.content.articleForm.statusPublished'),
    value: STATUS_PUBLISHED,
  },
  {
    label: $t('page.content.articleForm.statusArchived'),
    value: STATUS_ARCHIVED,
  },
]);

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

function applyArticleToForm(blog: BlogAdminRaw) {
  initializing = true;
  form.allowComment = blog.allow_comment;
  form.categoryId = blog.category_id;
  form.content = blog.content ?? '';
  form.isFeatured = blog.is_featured;
  form.isPinned = blog.is_pinned;
  form.publishedAt = blog.published_at ?? '';
  form.slug = blog.slug ?? '';
  form.status = blog.status ?? STATUS_DRAFT;
  form.summary = blog.summary ?? '';
  form.tagIds = (blog.tags ?? []).map((t) => t.id);
  form.title = blog.title ?? '';
  // Reset dirty after the next tick so the watcher above doesn't trip on this assignment.
  setTimeout(() => {
    initializing = false;
    dirty.value = false;
  }, 0);
}

watch(
  form,
  () => {
    if (!initializing) dirty.value = true;
  },
  { deep: true },
);

async function loadOptions() {
  try {
    const [categories, tags] = await Promise.all([
      listCategoriesApi('blog'),
      listTagsApi(),
    ]);
    categoryOptions.value = categories;
    tagOptions.value = tags;
  } catch {
    categoryOptions.value = [];
    tagOptions.value = [];
  }
}

async function loadArticle() {
  if (!editingId.value) return;
  loading.value = true;
  try {
    const blog = await getBlogAdminApi(editingId.value);
    editing.value = blog;
    applyArticleToForm(blog);
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.content.articleForm.loadFailed')),
    );
    router.replace('/content/articles');
  } finally {
    loading.value = false;
  }
}

function validate(): boolean {
  if (!form.title.trim()) {
    message.warning($t('page.content.articleForm.titleRequired'));
    return false;
  }
  if (!form.categoryId) {
    message.warning($t('page.content.articleForm.categoryRequired'));
    return false;
  }
  if (!form.content.trim()) {
    message.warning($t('page.content.articleForm.contentRequired'));
    return false;
  }
  return true;
}

function buildCreatePayload(): CreateBlogPayload {
  return {
    allow_comment: form.allowComment,
    category_id: form.categoryId as number,
    content: form.content,
    is_featured: form.isFeatured,
    is_pinned: form.isPinned,
    published_at: form.publishedAt || null,
    slug: form.slug.trim() || null,
    status: form.status,
    summary: form.summary.trim() || null,
    tag_ids: [...form.tagIds],
    title: form.title.trim(),
  };
}

function buildUpdatePayload(): UpdateBlogPayload {
  return {
    allow_comment: form.allowComment,
    category_id: form.categoryId as number,
    content: form.content,
    is_featured: form.isFeatured,
    is_pinned: form.isPinned,
    published_at: form.publishedAt || null,
    slug: form.slug.trim() || null,
    status: form.status,
    summary: form.summary.trim() || null,
    tag_ids: [...form.tagIds],
    title: form.title.trim(),
  };
}

async function persist(): Promise<boolean> {
  if (!validate()) return false;
  saving.value = true;
  try {
    if (isEditMode.value && editing.value) {
      await updateBlogApi(editing.value.id, buildUpdatePayload());
      message.success($t('page.content.articleForm.updateSuccess'));
    } else {
      await createBlogApi(buildCreatePayload());
      message.success($t('page.content.articleForm.createSuccess'));
    }
    dirty.value = false;
    return true;
  } catch (error: any) {
    message.error(
      extractError(error, $t('page.content.articleForm.loadFailed')),
    );
    return false;
  } finally {
    saving.value = false;
  }
}

async function handleSaveDraft() {
  form.status = STATUS_DRAFT;
  const ok = await persist();
  if (ok) router.replace('/content/articles');
}

async function handlePublish() {
  form.status = STATUS_PUBLISHED;
  const ok = await persist();
  if (ok) router.replace('/content/articles');
}

async function handleArchive() {
  form.status = STATUS_ARCHIVED;
  const ok = await persist();
  if (ok) router.replace('/content/articles');
}

function handleBack() {
  router.replace('/content/articles');
}

function confirmLeave(): boolean {
  if (!dirty.value) return true;
  // eslint-disable-next-line no-alert
  return window.confirm($t('page.content.articleForm.dirtyConfirm'));
}

onBeforeRouteLeave((_, __, next) => {
  if (confirmLeave()) next();
  else next(false);
});

function beforeWindowUnload(event: BeforeUnloadEvent) {
  if (dirty.value) {
    event.preventDefault();
    event.returnValue = '';
  }
}

onMounted(async () => {
  window.addEventListener('beforeunload', beforeWindowUnload);
  await loadOptions();
  await loadArticle();
});

onBeforeUnmount(() => {
  window.removeEventListener('beforeunload', beforeWindowUnload);
});
</script>

<template>
  <div class="flex h-full flex-col gap-3 p-4">
    <div
      class="bg-card border-border flex flex-wrap items-center justify-between gap-2 rounded border p-3"
    >
      <div class="flex flex-col">
        <span class="text-lg font-semibold">{{ headerTitle }}</span>
        <span
          v-if="isEditMode && editing"
          class="text-muted-foreground text-xs"
        >
          ID: {{ editing.id }} · slug: {{ editing.slug }}
        </span>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <TButton variant="outline" @click="handleBack">
          {{ $t('page.content.articleForm.back') }}
        </TButton>
        <TButton
          v-if="canSave"
          :loading="saving"
          theme="default"
          variant="outline"
          @click="handleSaveDraft"
        >
          {{ $t('page.content.articleForm.saveDraft') }}
        </TButton>
        <TButton
          v-if="canSave && form.status !== STATUS_ARCHIVED"
          :loading="saving"
          theme="warning"
          variant="outline"
          @click="handleArchive"
        >
          {{ $t('page.content.articleForm.archive') }}
        </TButton>
        <TButton
          v-if="canSave"
          :loading="saving"
          theme="primary"
          @click="handlePublish"
        >
          {{ $t('page.content.articleForm.publish') }}
        </TButton>
      </div>
    </div>

    <div
      class="bg-card border-border rounded border p-4"
      :class="{ 'opacity-60 pointer-events-none': loading }"
    >
      <TForm :data="form" label-align="top">
        <TFormItem name="title">
          <template #label>
            <span>
              {{ $t('page.content.articleForm.fieldTitle') }}<RequiredMark />
            </span>
          </template>
          <TInput
            v-model="form.title"
            :placeholder="$t('page.content.articleForm.titlePlaceholder')"
          />
        </TFormItem>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-2">
          <TFormItem name="slug">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>{{ $t('page.content.articleForm.fieldSlug') }}</span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.content.articleForm.slugHint') }}
                </span>
              </span>
            </template>
            <TInput
              v-model="form.slug"
              :placeholder="$t('page.content.articleForm.slugPlaceholder')"
            />
          </TFormItem>

          <TFormItem name="category">
            <template #label>
              <span>
                {{ $t('page.content.articleForm.fieldCategory')
                }}<RequiredMark />
              </span>
            </template>
            <TSelect
              v-model="form.categoryId"
              :placeholder="
                $t('page.content.articleForm.categoryPlaceholder')
              "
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
              {{ $t('page.content.articleForm.categoryEmptyHint') }}
            </div>
          </TFormItem>
        </div>

        <TFormItem
          :label="$t('page.content.articleForm.fieldSummary')"
          name="summary"
        >
          <TTextarea
            v-model="form.summary"
            :autosize="{ maxRows: 4, minRows: 2 }"
            :placeholder="$t('page.content.articleForm.summaryPlaceholder')"
          />
        </TFormItem>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-3">
          <TFormItem
            :label="$t('page.content.articleForm.fieldTags')"
            name="tags"
          >
            <TSelect
              v-model="form.tagIds"
              :options="tagSelectOptions"
              :placeholder="$t('page.content.articleForm.tagsPlaceholder')"
              filterable
              multiple
            />
          </TFormItem>

          <TFormItem
            :label="$t('page.content.articleForm.fieldStatus')"
            name="status"
          >
            <TSelect v-model="form.status" :options="statusOptions" />
          </TFormItem>

          <TFormItem
            :label="$t('page.content.articleForm.fieldPublishedAt')"
            name="publishedAt"
          >
            <TDatePicker
              v-model="form.publishedAt"
              :placeholder="
                $t('page.content.articleForm.publishedAtPlaceholder')
              "
              allow-input
              clearable
              enable-time-picker
              value-type="YYYY-MM-DD HH:mm:ss"
            />
          </TFormItem>
        </div>

        <div class="grid grid-cols-1 gap-x-4 md:grid-cols-3">
          <TFormItem name="isPinned">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>
                  {{ $t('page.content.articleForm.fieldIsPinned') }}
                </span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.content.articleForm.isPinnedHint') }}
                </span>
              </span>
            </template>
            <TSwitch v-model="form.isPinned" />
          </TFormItem>

          <TFormItem name="isFeatured">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>
                  {{ $t('page.content.articleForm.fieldIsFeatured') }}
                </span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.content.articleForm.isFeaturedHint') }}
                </span>
              </span>
            </template>
            <TSwitch v-model="form.isFeatured" />
          </TFormItem>

          <TFormItem name="allowComment">
            <template #label>
              <span class="flex flex-wrap items-baseline gap-x-2">
                <span>
                  {{ $t('page.content.articleForm.fieldAllowComment') }}
                </span>
                <span class="text-muted-foreground text-xs font-normal">
                  {{ $t('page.content.articleForm.allowCommentHint') }}
                </span>
              </span>
            </template>
            <TSwitch v-model="form.allowComment" />
          </TFormItem>
        </div>
      </TForm>
    </div>

    <div
      class="bg-card border-border flex min-h-0 flex-1 flex-col rounded border p-3"
    >
      <div class="mb-2 flex items-center gap-1">
        <span class="text-sm font-medium">
          {{ $t('page.content.articleForm.fieldContent') }}
        </span>
        <RequiredMark />
      </div>
      <div class="min-h-[480px] flex-1 overflow-hidden">
        <MdEditor
          v-model="form.content"
          :language="editorLanguage"
          :placeholder="$t('page.content.articleForm.contentPlaceholder')"
          :theme="editorTheme"
          class="size-full"
        />
      </div>
    </div>
  </div>
</template>
