// A/B experiment planner. Mirrors backend experiments/api/schemas.py.

import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";

import { postJson, request } from "../../shared/api/client";

export interface Baselines {
  weekly_shoppers: number; weeks: number;
  products: { product_id: number; name: string; category: string; share: number }[];
}
export interface SizeInput { baseline: number; lift: number; alpha: number; power: number }
export interface Size {
  per_group: number; total: number; rate_a: number; rate_b: number;
  curve: { per_group: number; power: number }[];
}
export interface SimulationInput {
  baseline: number; lift: number; alpha: number; per_group: number; runs: number; looks: number; seed: number;
}
export interface Simulation {
  example: {
    rate_a: number; rate_b: number; difference: number; low: number; high: number; p_value: number; significant: boolean;
  };
  true_difference: number; significant_share: number; peeking_share: number; looks: number;
  histogram: { difference: number; significant: number; not_significant: number }[];
}

export const useBaselines = () =>
  useQuery({ queryKey: ["experiments", "baselines"], queryFn: () => request<Baselines>("/api/experiments/baselines") });

export const useSize = (input: SizeInput | undefined) =>
  useQuery({
    queryKey: ["experiments", "size", input],
    queryFn: () => postJson<Size>("/api/experiments/size", input),
    enabled: input !== undefined,
    placeholderData: keepPreviousData,
  });

export const useSimulation = () =>
  useMutation({ mutationFn: (input: SimulationInput) => postJson<Simulation>("/api/experiments/simulate", input) });
