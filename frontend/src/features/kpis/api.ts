// KPI feature: measures with targets.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { postJson, remove, request } from "../../shared/api/client";
import type { Unit } from "../../shared/lib/measures";

export interface Kpi {
  id: number; name: string; metric: string; label: string; unit: Unit; target: number;
  direction: "up" | "down"; category: string | null; branch: string | null; month: string | null;
  actual: number | null; vs_previous_month_pct: number | null; vs_last_year_pct: number | null;
  status: "on_track" | "at_risk" | "off_track" | "no_data"; trend: { month: string; value: number }[];
}
export interface NewKpi { name: string; metric: string; target: number; direction: string; category: string | null; branch: string | null }

const KEY = ["kpis"];

export function useKpis() {
  return useQuery({ queryKey: KEY, queryFn: () => request<Kpi[]>("/api/kpis") });
}

export function useAddKpi() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (body: NewKpi) => postJson<Kpi>("/api/kpis", body),
    onSuccess: () => client.invalidateQueries({ queryKey: KEY }),
  });
}

export function useDeleteKpi() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => remove(`/api/kpis/${id}`),
    onSuccess: () => client.invalidateQueries({ queryKey: KEY }),
  });
}
