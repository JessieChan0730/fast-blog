<script lang="ts" setup>
import type { AnalysisOverviewItem } from '@vben/common-ui';
import type { EchartsUIType } from '@vben/plugins/echarts';

import { computed, nextTick, onMounted, ref } from 'vue';

import { AnalysisChartCard, AnalysisOverview } from '@vben/common-ui';
import { RotateCw } from '@vben/icons';
import { EchartsUI, useEcharts } from '@vben/plugins/echarts';

import { Button as TButton, Select as TSelect } from 'tdesign-vue-next';

import { message } from '#/adapter/tdesign';
import { getAnalysisOverviewApi } from '#/api/core';

import type { AnalysisOverviewRaw } from '#/api/core';

defineOptions({ name: 'Analytics' });

const emptyOverview: AnalysisOverviewRaw = {
  articleCount: 0,
  categoryArticles: [],
  commentCount: 0,
  heatmapYear: new Date().getFullYear(),
  heatmapYears: [],
  monthlyVisits: [],
  postHeatmap: [],
  todayVisits: 0,
  totalVisits: 0,
};

const analysis = ref<AnalysisOverviewRaw>({ ...emptyOverview });
const loading = ref(false);
const selectedHeatmapYear = ref(emptyOverview.heatmapYear);

const categoryChartRef = ref<EchartsUIType>();
const visitsChartRef = ref<EchartsUIType>();
const heatmapChartRef = ref<EchartsUIType>();

const { renderEcharts: renderCategoryChart } = useEcharts(categoryChartRef);
const { renderEcharts: renderVisitsChart } = useEcharts(visitsChartRef);
const { renderEcharts: renderHeatmapChart } = useEcharts(heatmapChartRef);

type ChartOption = Parameters<typeof renderCategoryChart>[0];

const overviewItems = computed<AnalysisOverviewItem[]>(() => [
  {
    icon: 'lucide:eye',
    title: '今日访问量',
    totalTitle: '累计访问量',
    totalValue: analysis.value.totalVisits,
    value: analysis.value.todayVisits,
  },
  {
    icon: 'lucide:file-text',
    title: '文章数',
    totalTitle: '分类数量',
    totalValue: analysis.value.categoryArticles.length,
    value: analysis.value.articleCount,
  },
  {
    icon: 'lucide:message-square',
    title: '评论数',
    totalTitle: '近 30 天访问',
    totalValue: analysis.value.monthlyVisits.reduce(
      (sum, item) => sum + item.visits,
      0,
    ),
    value: analysis.value.commentCount,
  },
  {
    icon: 'lucide:bar-chart-3',
    title: '累计访问量',
    totalTitle: '今日访问量',
    totalValue: analysis.value.todayVisits,
    value: analysis.value.totalVisits,
  },
]);

const heatmapYearOptions = computed(() => {
  const years =
    analysis.value.heatmapYears.length > 0
      ? analysis.value.heatmapYears
      : [selectedHeatmapYear.value];
  return years.map((year) => ({
    label: `${year} 年`,
    value: year,
  }));
});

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

function shortDate(value: string): string {
  const [, month = '', day = ''] = value.split('-');
  return month && day ? `${Number(month)}/${Number(day)}` : value;
}

function formatInteger(value: number): string {
  return new Intl.NumberFormat('zh-CN').format(value);
}

function buildCategoryOption(): ChartOption {
  const chartData = analysis.value.categoryArticles
    .filter((item) => item.count > 0)
    .map((item) => ({
      name: item.categoryName,
      value: item.count,
    }));

  return {
    legend: {
      bottom: 0,
      type: 'scroll',
    },
    series: [
      {
        center: ['50%', '46%'],
        data: chartData,
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowColor: 'rgba(0, 0, 0, 0.18)',
            shadowOffsetX: 0,
          },
        },
        radius: ['22%', '72%'],
        roseType: 'radius',
        type: 'pie',
      },
    ],
    title: chartData.length
      ? undefined
      : {
          left: 'center',
          text: '暂无分类文章',
          textStyle: {
            color: '#8c8c8c',
            fontSize: 14,
            fontWeight: 'normal',
          },
          top: 'middle',
        },
    tooltip: {
      formatter(params: any) {
        const percent = Number.isFinite(params.percent) ? params.percent : 0;
        return `${params.name}<br/>${params.marker}${formatInteger(
          params.value,
        )} 篇 (${percent}%)`;
      },
      trigger: 'item',
    },
  } as ChartOption;
}

function buildVisitsOption(): ChartOption {
  const labels = analysis.value.monthlyVisits.map((item) => shortDate(item.date));
  const values = analysis.value.monthlyVisits.map((item) => item.visits);

  return {
    grid: {
      bottom: 8,
      containLabel: true,
      left: 8,
      right: 16,
      top: 24,
    },
    series: [
      {
        areaStyle: {
          opacity: 0.16,
        },
        data: values,
        lineStyle: {
          width: 3,
        },
        name: '访问量',
        showSymbol: false,
        smooth: true,
        type: 'line',
      },
    ],
    tooltip: {
      trigger: 'axis',
    },
    xAxis: {
      axisTick: {
        show: false,
      },
      boundaryGap: false,
      data: labels,
      type: 'category',
    },
    yAxis: {
      minInterval: 1,
      splitNumber: 4,
      type: 'value',
    },
  } as ChartOption;
}

function buildHeatmapOption(): ChartOption {
  const points = analysis.value.postHeatmap.map((item) => [
    item.date,
    item.count,
  ]);
  const counts = analysis.value.postHeatmap.map((item) => item.count);
  const maxCount = Math.max(1, ...counts);
  const firstDay = analysis.value.postHeatmap[0]?.date;
  const lastDay =
    analysis.value.postHeatmap[analysis.value.postHeatmap.length - 1]?.date;

  return {
    calendar: {
      bottom: 48,
      cellSize: ['auto', 16],
      dayLabel: {
        firstDay: 1,
        nameMap: ['日', '一', '二', '三', '四', '五', '六'],
      },
      itemStyle: {
        borderColor: '#fff',
        borderWidth: 2,
      },
      left: 32,
      monthLabel: {
        nameMap: [
          '1月',
          '2月',
          '3月',
          '4月',
          '5月',
          '6月',
          '7月',
          '8月',
          '9月',
          '10月',
          '11月',
          '12月',
        ],
      },
      range: firstDay && lastDay ? [firstDay, lastDay] : undefined,
      right: 16,
      top: 28,
      yearLabel: {
        show: false,
      },
    },
    series: [
      {
        coordinateSystem: 'calendar',
        data: points,
        name: '写作篇数',
        type: 'heatmap',
      },
    ],
    tooltip: {
      formatter(params: any) {
        const [date, count] = params.value;
        return `${date}<br/>写作 ${formatInteger(count)} 篇`;
      },
    },
    visualMap: {
      bottom: 8,
      calculable: true,
      inRange: {
        color: ['#ebedf0', '#c6e48b', '#7bc96f', '#239a3b', '#196127'],
      },
      left: 'center',
      max: maxCount,
      min: 0,
      orient: 'horizontal',
      type: 'piecewise',
    },
  } as ChartOption;
}

function renderCharts() {
  renderCategoryChart(buildCategoryOption());
  renderVisitsChart(buildVisitsOption());
  renderHeatmapChart(buildHeatmapOption());
}

async function waitForChartLayout() {
  await nextTick();
  await new Promise<void>((resolve) => {
    requestAnimationFrame(() => resolve());
  });
}

async function loadAnalysis(year = selectedHeatmapYear.value) {
  loading.value = true;
  try {
    analysis.value = await getAnalysisOverviewApi({ year });
    selectedHeatmapYear.value = analysis.value.heatmapYear;
    await waitForChartLayout();
    renderCharts();
  } catch (error: any) {
    message.error(extractError(error, '加载分析数据失败'));
  } finally {
    loading.value = false;
  }
}

function refreshAnalysis() {
  loadAnalysis(selectedHeatmapYear.value);
}

function handleHeatmapYearChange(value: any) {
  const year = Number(value);
  if (Number.isFinite(year)) {
    loadAnalysis(year);
  }
}

onMounted(loadAnalysis);
</script>

<template>
  <div class="relative flex min-h-full flex-col">
    <div
      class="bg-card border-border relative flex items-center justify-between border-b px-6 py-4"
    >
      <h1 class="text-lg font-semibold">博客分析</h1>
      <TButton :loading="loading" theme="primary" variant="outline" @click="refreshAnalysis">
        <template #icon>
          <RotateCw class="size-4" />
        </template>
        刷新
      </TButton>
    </div>

    <div class="h-full p-4">
      <AnalysisOverview :items="overviewItems" />

      <div class="mt-5 grid grid-cols-1 gap-5 xl:grid-cols-2">
        <AnalysisChartCard title="分类下文章数量">
          <div class="relative">
            <EchartsUI ref="categoryChartRef" height="360px" />
            <div
              v-if="loading"
              class="bg-background/70 absolute inset-0 flex items-center justify-center text-sm"
            >
              加载中...
            </div>
          </div>
        </AnalysisChartCard>

        <AnalysisChartCard title="近 30 天访问量">
          <div class="relative">
            <EchartsUI ref="visitsChartRef" height="330px" />
            <div
              v-if="loading"
              class="bg-background/70 absolute inset-0 flex items-center justify-center text-sm"
            >
              加载中...
            </div>
          </div>
          <p class="text-muted-foreground mt-2 text-xs">
            当前后端没有每日访问明细，趋势按接口返回的零序列展示。
          </p>
        </AnalysisChartCard>
      </div>

      <AnalysisChartCard class="mt-5" title="博客写作热力图">
        <template #actions>
          <div class="flex items-center gap-2">
            <span class="text-muted-foreground whitespace-nowrap text-sm">年份</span>
            <TSelect
              v-model="selectedHeatmapYear"
              :disabled="loading"
              :options="heatmapYearOptions"
              class="w-32"
              @change="handleHeatmapYearChange"
            />
          </div>
        </template>
        <div class="relative min-h-[260px] min-w-0">
          <EchartsUI ref="heatmapChartRef" height="260px" />
          <div
            v-if="loading"
            class="bg-background/70 absolute inset-0 flex items-center justify-center text-sm"
          >
            加载中...
          </div>
        </div>
      </AnalysisChartCard>
    </div>
  </div>
</template>
