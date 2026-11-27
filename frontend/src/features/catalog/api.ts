// Catalog feature: stores, products, categories. Mirrors backend catalog/api/schemas.py.

import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";

export interface Store {
  id: number; name: string; city: string; street: string; postcode: string; lat: number; lon: number; catchment: string;
}
export interface Product {
  id: number; barcode: string; name: string; brand: string; quantity: string; category: string;
  tier: string; base_price: number; price_source: "open_prices" | "estimated"; nutriscore: string;
}
export interface Meta {
  stores: Store[]; products: Product[]; categories: string[];
  first_week: string; last_week: string; customers: number; transaction_lines: number;
  real_prices: number;
}

/** Reference data. Loaded once and shared by every page through the query cache. */
export function useMeta() {
  return useQuery({
    queryKey: ["meta"],
    queryFn: () => request<Meta>(`/api/meta`),
    staleTime: Infinity,
  });
}
