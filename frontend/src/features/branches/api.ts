// Branches feature: one row per store and a deep view of each. Mirrors backend branches/api/schemas.py.

import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";

export interface Branch {
  id: number; name: string; city: string; catchment: string; lat: number; lon: number;
  customers: number; revenue_4w: number; growth: number; avg_basket: number; promo_share: number;
  revenue_per_customer: number; spend_index: number; forecast_revenue_4w: number;
  stockout_risks: number; overstocks: number; top_segment: string;
}
export interface MixRow { name: string; share: number; network_share: number; index: number }
export interface BranchDetail {
  branch: Branch;
  weekly_revenue: { week_start: string; value: number }[];
  categories: MixRow[]; segments: MixRow[];
  top_products: { product: string; category: string; units: number; revenue: number }[];
  risks: { product: string; status: string; stock_on_hand: number; forecast_4w: number; weeks_of_cover: number }[];
  flyer_prep: { product: string; base_units: number; promo_units: number; stock_on_hand: number; order_units: number }[];
  insights: string[];
}

export function useBranches() {
  return useQuery({ queryKey: ["branches"], queryFn: () => request<Branch[]>("/api/branches") });
}

export function useBranch(id: number | undefined) {
  return useQuery({
    queryKey: ["branches", id],
    queryFn: () => request<BranchDetail>(`/api/branches/${id}`),
    enabled: id !== undefined,
  });
}
