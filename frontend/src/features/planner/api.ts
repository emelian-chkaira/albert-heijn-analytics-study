// Flyer planner: drafts for the coming weeks. Mirrors backend planner/api/schemas.py.

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { postJson, remove, request } from "../../shared/api/client";

export interface Pin { week_start: string; product_id: number; discount: number | null }
export interface Ban { product_id: number; week_start: string | null }
export interface Settings {
  weeks: number; size: number; max_per_category: number; cooldown_weeks: number;
  weight_margin: number; weight_revenue: number; weight_volume: number; weight_stock: number; weight_events: number;
  max_weekly_loss: number; cannibalisation: number; pull_forward: number;
  lead_days_fresh: number; lead_days_other: number;
  event_lifts: Record<string, number>; pins: Pin[]; bans: Ban[];
}
export interface PlanEvent {
  key: string; name: string; kind: string; start: string; end: string; lift: number; tip: string; products: string[];
}
export interface Options {
  weeks: string[]; today: string; defaults: Settings; events: PlanEvent[];
  accuracy: { weeks_ahead: number; wape: number; naive_wape: number }[];
}
export interface LadderStep { discount: number; units: number; net_margin: number; extra_revenue: number; allowed: boolean }
export type Status = "picked" | "pinned" | "planned" | "available" | "blocked";
export interface Entry {
  product_id: number; name: string; category: string; status: Status; reason: string; discount: number;
  base_price: number; offer_price: number; units: number; high_units: number; base_units: number;
  extra_units: number; extra_revenue: number; gross_margin: number; net_margin: number; score: number;
  event_lift: number; events: string[]; recent_promo: boolean; stockout_share: number; overstock_share: number;
  stock_on_hand: number | null; order_by: string; order_late: boolean; ladder: LadderStep[];
}
export interface Totals {
  items: number; planned: number; own_margin: number; net_margin: number; gross_margin: number;
  extra_revenue: number; extra_units: number; avg_discount: number; categories: number;
}
export interface Week {
  week_start: string; events: { key: string; name: string; kind: string }[]; warnings: string[];
  totals: Totals; entries: Entry[];
}
export interface Plan { weeks: Week[]; totals: Totals }

interface Group { promotions: number; uplift: number; margin_effect: number; revenue_effect: number }
interface ProductResult { name: string; category: string; promotions: number; uplift: number; margin_effect: number }
export interface Review {
  promotions: number; paid_off_share: number; uplift: number; dip: number; cannibalisation: number;
  margin_effect: number; revenue_effect: number;
  by_discount: (Group & { discount: number })[]; by_category: (Group & { category: string })[];
  by_month: (Group & { month: string })[]; best: ProductResult[]; worst: ProductResult[];
}
export interface SavedPlan { id: number; name: string; settings: Settings; totals: Totals; created_at: string }

export const useOptions = () =>
  useQuery({ queryKey: ["planner", "options"], queryFn: () => request<Options>("/api/planner/options") });

export const usePlan = (settings: Settings | undefined) =>
  useQuery({
    queryKey: ["planner", "plan", settings],
    queryFn: () => postJson<Plan>("/api/planner/plan", settings),
    enabled: settings !== undefined,
    placeholderData: keepPreviousData,   // keep the old draft on screen while the new one is computed
  });

export const useReview = () =>
  useQuery({ queryKey: ["planner", "review"], queryFn: () => request<Review>("/api/planner/promotions") });

export interface PublishedFlyer {
  week_start: string; published_at: string;
  items: { product_id: number; discount: number; offer_price: number }[];
}
const PUBLISHED = ["planner", "published"];   // the shopper flyer reads the same key
export const usePublished = () =>
  useQuery({ queryKey: PUBLISHED, queryFn: () => request<PublishedFlyer | null>("/api/planner/published") });

export function usePublish() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (settings: Settings) => postJson<PublishedFlyer>("/api/planner/published", settings),
    onSuccess: () => client.invalidateQueries({ queryKey: PUBLISHED }),
  });
}

export function useWithdraw() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () => remove("/api/planner/published"),
    onSuccess: () => client.invalidateQueries({ queryKey: PUBLISHED }),
  });
}

const SAVED = ["planner", "saved"];
export const useSavedPlans = () =>
  useQuery({ queryKey: SAVED, queryFn: () => request<SavedPlan[]>("/api/planner/plans") });

export function useSavePlan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string; settings: Settings }) => postJson<SavedPlan>("/api/planner/plans", body),
    onSuccess: () => client.invalidateQueries({ queryKey: SAVED }),
  });
}

export function useDeletePlan() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => remove(`/api/planner/plans/${id}`),
    onSuccess: () => client.invalidateQueries({ queryKey: SAVED }),
  });
}
