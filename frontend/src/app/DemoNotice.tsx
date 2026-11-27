import { useQuery } from "@tanstack/react-query";

import { request } from "../shared/api/client";

/** Shown only on a public copy, where the server refuses every change. */
export function DemoNotice() {
  const mode = useQuery({
    queryKey: ["mode"],
    queryFn: () => request<{ public_demo: boolean }>("/api/mode"),
    staleTime: Infinity,
  });
  if (!mode.data?.public_demo) return null;
  return (
    <p className="demo-notice" role="note">
      <strong>Public demo.</strong> Explore and calculate freely; saving, uploading and publishing are
      switched off. Shoppers and sales are simulated.
    </p>
  );
}
