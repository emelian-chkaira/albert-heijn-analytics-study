// Dataset feature: browse the tables behind the dashboard. Mirrors backend dataset/api/schemas.py.

import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { query, request } from "../../shared/api/client";

export interface DataColumn { name: string; type: string; key: boolean }
export interface DataTable {
  name: string; feature: string; origin: "real" | "simulated" | "model output";
  one_row_is: string; note: string; rows: number; columns: DataColumn[];
}
export interface DataRows {
  table: string; page: number; size: number; total: number;
  columns: DataColumn[]; rows: unknown[][];
}

export function useDataTables() {
  return useQuery({ queryKey: ["dataset"], queryFn: () => request<DataTable[]>("/api/dataset") });
}

export function useDataRows(table: string, page: number, size: number) {
  return useQuery({
    queryKey: ["dataset", table, page, size],
    queryFn: () => request<DataRows>(`/api/dataset/${table}${query({ page, size })}`),
    placeholderData: keepPreviousData,
  });
}
