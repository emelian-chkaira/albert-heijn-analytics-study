import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { query, request } from "../../shared/api/client";

export interface WeekValue { week_start: string; value: number }
export interface CustomerRow {
  id: number; segment_id: number; segment: string; home_store: string;
  weekly_spend: number; visits_per_week: number; recency_weeks: number;
}
export interface CustomerPage { total: number; items: CustomerRow[] }
export type OfferType = "cross_sell" | "lapsed_favourite" | "win_back";
export interface Offer {
  rank: number; product_id: number; product: string; brand: string; quantity: string;
  category: string; offer_type: OfferType; discount: number; base_price: number;
  offer_price: number; score: number; reason: string;
}
export interface FlyerPick {
  rank: number; product: string; category: string; regular_price: number;
  offer_price: number; discount: number; match: number;
}
export interface CustomerDetail {
  id: number; segment_id: number; segment: string; home_store: string;
  visits_per_week: number; avg_basket_value: number; avg_items: number; weekly_spend: number;
  promo_share: number; premium_share: number; weekend_share: number; recency_weeks: number;
  category_shares: Record<string, number>; weekly_spend_series: WeekValue[];
  top_products: { product: string; category: string; weeks_bought: number; units: number }[];
  offers: Offer[];
  flyer: FlyerPick[];
}
export interface CustomerFilter {
  segment_id?: number; store_id?: number; lapsing?: boolean; limit: number; offset: number;
}

export function useCustomers(filter: CustomerFilter) {
  return useQuery({
    queryKey: ["customers", filter],
    queryFn: () => request<CustomerPage>(`/api/customers${query({ ...filter })}`),
    placeholderData: keepPreviousData, // keep the old page visible while the next one loads
  });
}

export function useCustomer(id: number | undefined) {
  return useQuery({
    queryKey: ["customers", "detail", id],
    queryFn: () => request<CustomerDetail>(`/api/customers/${id}`),
    enabled: id !== undefined,
  });
}
