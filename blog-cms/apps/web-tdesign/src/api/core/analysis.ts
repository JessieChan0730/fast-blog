import { requestClient } from '#/api/request';

export interface AnalysisCategoryArticleRaw {
  categoryId: number;
  categoryName: string;
  count: number;
}

export interface AnalysisDailyCountRaw {
  count: number;
  date: string;
}

export interface AnalysisDailyVisitRaw {
  date: string;
  visits: number;
}

export interface AnalysisOverviewRaw {
  articleCount: number;
  categoryArticles: AnalysisCategoryArticleRaw[];
  commentCount: number;
  heatmapYear: number;
  heatmapYears: number[];
  monthlyVisits: AnalysisDailyVisitRaw[];
  postHeatmap: AnalysisDailyCountRaw[];
  todayVisits: number;
  totalVisits: number;
}

export interface GetAnalysisOverviewParams {
  year?: number;
}

export async function getAnalysisOverviewApi(
  params?: GetAnalysisOverviewParams,
): Promise<AnalysisOverviewRaw> {
  return requestClient.get<AnalysisOverviewRaw>('/analysis/overview', {
    params,
  });
}
