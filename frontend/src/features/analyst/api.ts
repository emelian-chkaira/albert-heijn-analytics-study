// The AI analyst: ask a question, get text plus the tables and charts behind it.
import { useMutation, useQuery } from "@tanstack/react-query";

import { postJson, request } from "../../shared/api/client";
import type { Artifact } from "../../shared/ui/Artifacts";

export interface Answer { answer: string; steps: string[]; artifacts: Artifact[]; mode: "claude" | "offline" }

export function useStatus() {
  return useQuery({ queryKey: ["analyst", "status"], queryFn: () => request<{ mode: Answer["mode"] }>("/api/analyst/status") });
}

export function useAsk() {
  return useMutation({
    mutationFn: (body: { question: string; history: { question: string; answer: string }[] }) =>
      postJson<Answer>("/api/analyst/ask", body),
  });
}
