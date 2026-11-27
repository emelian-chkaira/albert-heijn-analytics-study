// Model quality feature: evaluation results of the three models.

import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";

export interface Metric { model: string; horizon: number; wape: number; mae: number; bias: number }
export interface ForecastReport {
  train_rows: number; test_rows: number; test_start: string; test_end: string;
  interval_target: number; interval_coverage: number;
  feature_importance: { feature: string; importance: number }[];
}
export interface ForecastQuality { metrics: Metric[]; report: ForecastReport }
export interface SegmentationReport {
  features: string[]; silhouette_by_k: Record<string, number>; chosen_k: number;
  adjusted_rand_index: number; crosstab: Record<string, Record<string, number>>;
}
export interface OfferSummary {
  evaluation: Record<string, number>;
  by_type: { offer_type: string; offers: number; avg_discount: number }[];
  top_products: { product: string; category: string; offers: number }[];
  customers_with_offers: number;
}

export function useForecastQuality() {
  return useQuery({
    queryKey: ["quality", "forecast"],
    queryFn: () => request<ForecastQuality>(`/api/forecast/metrics`),
  });
}

export function useSegmentationReport() {
  return useQuery({
    queryKey: ["quality", "segments"],
    queryFn: () => request<SegmentationReport>(`/api/segments/report`),
  });
}

export function useOfferSummary() {
  return useQuery({
    queryKey: ["quality", "offers"],
    queryFn: () => request<OfferSummary>(`/api/offers/summary`),
  });
}
