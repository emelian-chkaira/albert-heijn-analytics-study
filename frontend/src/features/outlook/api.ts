// Outlook feature: quarterly performance and business forecasts.
import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { query, request } from "../../shared/api/client";
import type { Unit } from "../../shared/lib/measures";

export interface MeasureOption { key: string; label: string; unit: Unit; additive: boolean }
export interface Options { metrics: MeasureOption[]; categories: string[]; branches: string[]; splits: string[] }
export interface Quarter {
  quarter: string; value: number; qoq_pct: number | null; yoy_pct: number | null;
  complete: boolean; days_covered_pct: number;
}
export interface Projection { quarter: string; actual_to_date: number; expected: number; low: number; high: number }
export interface Review {
  label: string; unit: Unit; data_from: string; data_to: string; quarters: Quarter[];
  groups: { group: string; quarters: Quarter[] }[]; projection: Projection[];
  projection_method: { model: string; wape_pct: number } | null; note: string | null;
}
export interface Score { model: string; mase: number; mae: number; rmse: number; wape_pct: number | null }
export interface Forecast {
  label: string; unit: Unit; grain: string; model: string; ensemble_members: string[];
  accuracy: Omit<Score, "model">; skill_vs_naive_pct: number | null;
  backtest: { folds: number; steps_per_fold: number }; leaderboard: Score[];
  history: { period: string; value: number }[];
  forecast: { period: string; value: number; low_80: number; high_80: number; low_95: number; high_95: number }[];
  total: number; anomalies: { period: string; value: number }[]; notes: string[];
}
export interface ForecastRequest { metric: string; grain: string; horizon: number; category: string; branch: string }

export function useOptions() {
  return useQuery({ queryKey: ["outlook", "options"], queryFn: () => request<Options>("/api/outlook/options") });
}

export function useReview(metric: string, split: string) {
  return useQuery({
    queryKey: ["outlook", "quarters", metric, split],
    queryFn: () => request<Review>(`/api/outlook/quarters${query({ metric, split })}`),
    placeholderData: keepPreviousData,
  });
}

export function useBusinessForecast(params: ForecastRequest) {
  return useQuery({
    queryKey: ["outlook", "forecast", params],
    queryFn: () => request<Forecast>(`/api/outlook/forecast${query({ ...params })}`),
    placeholderData: keepPreviousData,
  });
}

export const modelName = (m: string) => m.replaceAll("_", " ");
