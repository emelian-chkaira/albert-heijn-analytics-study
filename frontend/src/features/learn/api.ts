// A few live numbers for the "Statistics in practice" page, from the other features' endpoints.

import { useQuery } from "@tanstack/react-query";

import { request } from "../../shared/api/client";
import { num, pct } from "../../shared/lib/format";

const get = <T,>(path: string) => () => request<T>(path);

export function useFacts() {
  const planner = useQuery({
    queryKey: ["learn", "planner"],
    queryFn: get<{ accuracy: { weeks_ahead: number; wape: number; naive_wape: number }[] }>("/api/planner/options"),
  });
  const promotions = useQuery({
    queryKey: ["planner", "review"],
    queryFn: get<{ promotions: number; uplift: number; paid_off_share: number }>("/api/planner/promotions"),
  });
  const segments = useQuery({
    queryKey: ["quality", "segments"],
    queryFn: get<{ chosen_k: number; silhouette_by_k: Record<string, number> }>("/api/segments/report"),
  });
  const offers = useQuery({
    queryKey: ["quality", "offers"],
    queryFn: get<{ evaluation: Record<string, number>; customers_with_offers: number }>("/api/offers/summary"),
  });

  const first = planner.data?.accuracy[0];
  const last = planner.data?.accuracy.at(-1);
  const p = promotions.data;
  const k = segments.data;
  return {
    forecast: first && `Error ${pct(first.wape, 1)} one week ahead, against ${pct(first.naive_wape, 1)} for "same as last week".`,
    horizon: first && last && `${pct(first.wape, 1)} at ${first.weeks_ahead} week, ${pct(last.wape, 1)} at ${last.weeks_ahead} weeks.`,
    promotions: p && `${num(p.promotions)} promotion weeks: median uplift ${pct(p.uplift)}, but only ${pct(p.paid_off_share)} earned extra margin.`,
    segments: k && `${k.chosen_k} groups, silhouette ${k.silhouette_by_k[String(k.chosen_k)]?.toFixed(2)}.`,
    offers: offers.data && `${num(offers.data.customers_with_offers)} simulated shoppers have a personal offer.`,
  };
}
