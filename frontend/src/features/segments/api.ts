import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";

export interface SegmentProfile {
  visits_per_week: number; avg_basket_value: number; avg_items: number; weekly_spend: number;
  promo_share: number; premium_share: number; weekend_share: number;
  category_share: Record<string, number>; category_index: Record<string, number>;
}
export interface Segment {
  id: number; name: string; description: string; size: number; share: number;
  profile: SegmentProfile; offer_mix: Record<string, number>; top_offered_products: string[];
}
export interface ScatterPoint { customer_id: number; segment_id: number; x: number; y: number }

export function useSegments() {
  return useQuery({
    queryKey: ["segments"],
    queryFn: () => request<Segment[]>(`/api/segments`),
  });
}

export function useSegmentMap() {
  return useQuery({
    queryKey: ["segments", "scatter"],
    queryFn: () => request<ScatterPoint[]>(`/api/segments/scatter`),
  });
}
