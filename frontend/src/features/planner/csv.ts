// The drafted plan as a spreadsheet file, built in the browser.

import type { Plan } from "./api";
import { inFlyer } from "./WeekDetail";

// Quote every text and defuse anything a spreadsheet would read as a formula.
const cell = (value: string | number) =>
  typeof value === "number" ? String(value) : `"${(/^[=+\-@]/.test(value) ? `'${value}` : value).replaceAll('"', '""')}"`;

export function downloadPlan(plan: Plan) {
  const header = ["week_start", "product", "category", "status", "discount", "regular_price", "offer_price",
    "expected_units", "high_case_units", "extra_revenue", "net_margin", "order_by"];
  const rows = plan.weeks.flatMap((week) =>
    inFlyer(week).map((e) => [week.week_start, e.name, e.category, e.status, e.discount, e.base_price, e.offer_price,
      Math.round(e.units), Math.round(e.high_units), Math.round(e.extra_revenue), Math.round(e.net_margin), e.order_by]),
  );
  const text = [header, ...rows].map((r) => r.map(cell).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([text], { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "flyer-plan.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
