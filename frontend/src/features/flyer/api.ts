// Flyer feature: next week's suggested folder. Mirrors backend flyer/api/schemas.py.

import { useQuery } from "@tanstack/react-query";

import { query, request } from "../../shared/api/client";

export interface LadderStep { discount: number; units: number; extra_margin: number | null }
export interface FlyerItem {
  rank: number; product_id: number; role: "margin driver" | "traffic builder";
  product: string; category: string; quantity: string; regular_price: number;
  offer_price: number; discount: number; base_units: number; promo_units: number;
  extra_units: number; uplift: number; extra_revenue: number; extra_margin: number;
  ladder: LadderStep[]; reason: string; best_segment: string | null; best_segment_share: number;
}
export interface PlannedPromo {
  product_id: number; product: string; category: string; quantity: string;
  regular_price: number; offer_price: number; discount: number;
}
export interface Flyer {
  week_start: string;
  summary: {
    items: number; margin_drivers: number; traffic_builders: number; extra_units: number;
    extra_revenue: number; extra_margin: number; driver_margin: number;
    builder_margin_cost: number; avg_discount: number; branch_order_units: number;
  };
  items: FlyerItem[];
  excluded: { product: string; reason: string }[];
  planned: PlannedPromo[];
}
export interface BranchOrder {
  store_id: number; store: string; product_id: number; product: string;
  base_units: number; promo_units: number; high_units: number; stock_on_hand: number; order_units: number;
}

export function useFlyer() {
  return useQuery({ queryKey: ["flyer"], queryFn: () => request<Flyer>("/api/flyer") });
}

export function useFlyerOrders(storeId?: number) {
  return useQuery({
    queryKey: ["flyer", "orders", storeId],
    queryFn: () => request<BranchOrder[]>(`/api/flyer/orders${query({ store_id: storeId })}`),
  });
}

/** A draft the Flyer planner published for next week; null when the standard flyer applies. */
export interface Published {
  week_start: string; items: { product_id: number; discount: number; offer_price: number }[];
}
export const usePublished = () =>
  useQuery({ queryKey: ["planner", "published"], queryFn: () => request<Published | null>("/api/planner/published") });
