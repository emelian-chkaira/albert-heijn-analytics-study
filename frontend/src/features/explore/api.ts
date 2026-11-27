// Data explorer: analysis datasets, SQL and uploads.
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { postJson, remove, request } from "../../shared/api/client";

export interface Column { name: string; kind: "number" | "date" | "text" | "boolean" }
export interface Dataset {
  key: string; title: string; one_row_is: string; note: string; uploaded: boolean;
  rows: number; columns: Column[];
}
export interface Rows { columns: string[]; rows: Record<string, string | number | boolean | null>[] }
export interface Profile {
  rows: number;
  columns: { name: string; kind: string; missing: number; unique: number; min?: number | string; max?: number | string; mean?: number; top?: Record<string, number> }[];
}

const DATASETS = ["data", "datasets"];

export function useDatasets() {
  return useQuery({ queryKey: DATASETS, queryFn: () => request<Dataset[]>("/api/data/datasets") });
}

export function useProfile(key: string, enabled: boolean) {
  return useQuery({
    queryKey: ["data", "profile", key],
    queryFn: () => request<Profile>(`/api/data/datasets/${key}/profile`),
    enabled,
  });
}

export function useRows(key: string) {
  return useQuery({
    queryKey: ["data", "rows", key],
    queryFn: () => request<Rows & { total: number }>(`/api/data/datasets/${key}/rows?size=10`),
    placeholderData: keepPreviousData,
  });
}

export function useSql() {
  return useMutation({
    mutationFn: (body: { dataset: string; sql: string }) => postJson<Rows & { truncated: boolean }>("/api/data/query", body),
  });
}

export function useUpload() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return request<{ key: string }>("/api/data/upload", { method: "POST", body: form });
    },
    onSuccess: () => client.invalidateQueries({ queryKey: DATASETS }),
  });
}

export function useDeleteDataset() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (key: string) => remove(`/api/data/datasets/${key}`),
    onSuccess: () => client.invalidateQueries({ queryKey: DATASETS }),
  });
}
