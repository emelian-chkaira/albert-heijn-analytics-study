// Number and date formatting used across the pages.

const euro0 = new Intl.NumberFormat("en-GB", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const euro2 = new Intl.NumberFormat("en-GB", { style: "currency", currency: "EUR" });
const number0 = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 0 });
const dayMonth = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short" });
const dayMonthYear = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

export const eur = (v: number) => euro0.format(v);
export const eurCents = (v: number) => euro2.format(v);
export const num = (v: number) => number0.format(v);
export const pct = (v: number, digits = 0) => `${(v * 100).toFixed(digits)}%`;
export const signedPct = (v: number, digits = 1) => `${v >= 0 ? "+" : ""}${(v * 100).toFixed(digits)}%`;
export const shortDate = (iso: string) => dayMonth.format(new Date(iso));
export const longDate = (iso: string) => dayMonthYear.format(new Date(iso));

// One fixed colour per segment id, used on every page so a segment is
// recognisable everywhere.
// The colours themselves live in styles.css (--seg-1 ... --seg-8) so they can change with the theme.
export const SEGMENT_COLOR_COUNT = 8;
export const segmentColor = (id: number) => `var(--seg-${((id - 1) % SEGMENT_COLOR_COUNT) + 1})`;

export const OFFER_LABEL: Record<string, string> = {
  cross_sell: "Cross-sell",
  lapsed_favourite: "Lapsed favourite",
  win_back: "Win-back",
};

export const MODEL_LABEL: Record<string, string> = {
  model: "Gradient boosting model",
  naive_last_week: "Naive: same as last week",
  moving_average_4w: "4-week moving average",
  same_week_last_year: "Same week last year",
};
