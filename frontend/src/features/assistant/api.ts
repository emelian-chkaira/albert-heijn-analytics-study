// Assistant feature: search the project documentation by meaning.
// Mirrors backend assistant/api/schemas.py.

import { useQuery } from "@tanstack/react-query";

import { query, request } from "../../shared/api/client";

export interface Hit { source: string; heading: string; text: string; score: number }
export interface SearchResult { query: string; hits: Hit[] }

export function useDocSearch(text: string) {
  return useQuery({
    queryKey: ["assistant", "search", text],
    queryFn: () => request<SearchResult>(`/api/assistant/search${query({ q: text, k: 5 })}`),
    enabled: text.trim().length >= 2,
  });
}
