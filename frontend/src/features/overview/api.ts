import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";

export interface WeekValue { week_start: string; value: number }
export interface Overview {
  last_week: string; revenue_4w: number; revenue_prev_4w: number; units_4w: number;
  active_customers_4w: number; customers: number; forecast_units_4w: number;
  model_wape: number; naive_wape: number; stockout_risks: number; overstocks: number;
  offers: number; segments: number; weekly_revenue: WeekValue[];
}

export function useOverview() {
  return useQuery({
    queryKey: ["overview"],
    queryFn: () => request<Overview>(`/api/overview`),
  });
}
