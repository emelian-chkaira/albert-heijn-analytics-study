// Analytics lab: analysis descriptions, running them, and pinning them.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { postJson, remove, request } from "../../shared/api/client";
import type { Artifact } from "../../shared/ui/Artifacts";

export interface Param {
  name: string; label: string; type: "column" | "columns" | "number" | "choice";
  kind: string | null; hint: string; default: number | string | null; choices: string[]; required: boolean;
}
export type Inputs = Record<string, string | number | string[]>;
export interface Analysis {
  key: string; title: string; category: string; description: string; dataset: string;
  example: Inputs; params: Param[];
}
export interface Result { summary: string[]; artifacts: Artifact[] }
export interface Run { key: string; dataset: string; inputs: Inputs }
export interface Pin { id: number; title: string; dataset: string; analysis: string; inputs: Inputs }

export function useAnalyses() {
  return useQuery({ queryKey: ["lab", "analyses"], queryFn: () => request<Analysis[]>("/api/lab/analyses") });
}

const runAnalysis = ({ key, dataset, inputs }: Run) => postJson<Result>(`/api/lab/analyses/${key}`, { dataset, inputs });

/** Results are cached by their inputs, so going back to an analysis is instant. */
export function useResult(run: Run | null) {
  return useQuery({
    queryKey: ["lab", "result", run],
    queryFn: () => runAnalysis(run!),
    enabled: run !== null,
    retry: false,
  });
}

export function usePins() {
  return useQuery({ queryKey: ["pins"], queryFn: () => request<Pin[]>("/api/pins") });
}

export function useAddPin() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (pin: Omit<Pin, "id">) => postJson<Pin>("/api/pins", pin),
    onSuccess: () => client.invalidateQueries({ queryKey: ["pins"] }),
  });
}

export function useDeletePin() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => remove(`/api/pins/${id}`),
    onSuccess: () => client.invalidateQueries({ queryKey: ["pins"] }),
  });
}
