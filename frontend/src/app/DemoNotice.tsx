import { useQuery } from "@tanstack/react-query";

import { request } from "../shared/api/client";

/** How this copy is hosted: a public copy refuses changes and may leave features off. */
export function useMode() {
  return useQuery({
    queryKey: ["mode"],
    queryFn: () => request<{ public_demo: boolean; document_search: boolean }>("/api/mode"),
    staleTime: Infinity,
  }).data;
}

/** Shown only on a public copy. */
export function DemoNotice() {
  if (!useMode()?.public_demo) return null;
  return (
    <p className="demo-notice" role="note">
      <strong>Public demo.</strong> Explore and calculate freely; saving, uploading and publishing are
      switched off. Shoppers and sales are simulated. The free server is small, so some pages take a while.
    </p>
  );
}
