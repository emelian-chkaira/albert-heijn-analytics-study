// Forecast feature: data types, API calls and query hooks.

import { useMutation, useQuery } from "@tanstack/react-query";

import { postJson, query, request } from "../../shared/api/client";

export interface HistoryPoint { week_start: string; units: number; revenue: number; promo: boolean }
export interface ForecastPoint { week_start: string; p10: number; p50: number; p90: number }
export interface Series { history: HistoryPoint[]; forecast: ForecastPoint[]; series_count: number }
export type RiskStatus = "stockout_risk" | "ok" | "overstock";
export interface Risk {
  store_id: number; store: string; product_id: number; product: string; category: string;
  stock_on_hand: number; forecast_4w: number; weeks_of_cover: number; status: RiskStatus;
}
export interface WhatIf {
  points: { week_start: string; baseline: number; scenario: number }[];
  baseline_units: number; scenario_units: number; uplift: number;
  baseline_revenue: number; scenario_revenue: number;
}
export interface SeriesFilter { store_id?: number; product_id?: number; category?: string }

export function useSeries(filter: SeriesFilter) {
  return useQuery({
    queryKey: ["forecast", "series", filter],
    queryFn: () => request<Series>(`/api/forecast/series${query({ ...filter })}`),
  });
}

export function useRisks(storeId?: number, status?: string) {
  return useQuery({
    queryKey: ["forecast", "risks", storeId, status],
    queryFn: () =>
      request<Risk[]>(`/api/forecast/risks${query({ store_id: storeId, status })}`),
  });
}

export function useWhatIf() {
  return useMutation({
    mutationFn: (body: { store_id: number; product_id: number; discount: number }) =>
      postJson<WhatIf>(`/api/forecast/what-if`, body),
  });
}
