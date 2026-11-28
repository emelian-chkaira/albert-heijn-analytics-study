// The live figures the case studies are built on, read from the other features' endpoints.

import { useQuery } from "@tanstack/react-query";

import { postJson, request } from "../../shared/api/client";

export interface Promotions {
  promotions: number; paid_off_share: number; uplift: number; margin_effect: number; revenue_effect: number;
  by_discount: { discount: number; promotions: number; uplift: number; margin_effect: number }[];
  by_category: { category: string; promotions: number; margin_effect: number }[];
}
export interface ForecastMetrics {
  metrics: { model: string; horizon: number; wape: number; bias: number }[];
  report: { interval_target: number; interval_coverage: number };
}
export interface Offers { evaluation: Record<string, number> }
export interface Segments { chosen_k: number; silhouette_by_k: Record<string, number>; adjusted_rand_index: number }
export interface Horizon { accuracy: { weeks_ahead: number; wape: number; naive_wape: number }[] }

const get = <T,>(key: string, path: string) => () =>
  useQuery({ queryKey: ["cases", key], queryFn: () => request<T>(path) });

export const usePromotions = get<Promotions>("promotions", "/api/planner/promotions");
export const useForecastMetrics = get<ForecastMetrics>("forecast", "/api/forecast/metrics");
export const useOffers = get<Offers>("offers", "/api/offers/summary");
export const useSegments = get<Segments>("segments", "/api/segments/report");
export const useHorizon = get<Horizon>("horizon", "/api/planner/options");

/** Shoppers per group needed to tell the model apart from the simple rule. */
export const useTestSize = (baseline: number | undefined, lift: number | undefined) =>
  useQuery({
    queryKey: ["cases", "size", baseline, lift],
    queryFn: () => postJson<{ per_group: number }>("/api/experiments/size", { baseline, lift, alpha: 0.05, power: 0.8 }),
    enabled: baseline !== undefined && lift !== undefined && lift > 0,
  });
