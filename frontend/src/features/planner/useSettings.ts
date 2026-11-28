// The planner's choices, remembered in this browser, and the actions that change them.

import { useState } from "react";

import { usePersisted } from "../../shared/lib/usePersisted";
import type { Settings } from "./api";

export function useSettings(defaults: Settings | undefined) {
  const [saved, setSaved] = usePersisted<Partial<Settings>>("gi-planner", {});
  const settings: Settings | undefined = defaults && { ...defaults, ...saved };

  const [history, setHistory] = useState<Partial<Settings>[]>([]);   // for Undo; sliders are not recorded
  const record = () => setHistory((past) => [...past.slice(-19), saved]);

  const change = (patch: Partial<Settings>) => setSaved((current) => ({ ...current, ...patch }));
  const apply = (patch: Partial<Settings>) => { record(); change(patch); };
  const allowed = (discount: number | null) => (discount !== null && discount >= 0.15 && discount <= 0.25 ? discount : null);
  const without = (week: string, product: number) => ({
    pins: (settings?.pins ?? []).filter((p) => !(p.week_start === week && p.product_id === product)),
    bans: (settings?.bans ?? []).filter((b) => !(b.week_start === week && b.product_id === product)),
  });

  return {
    settings,
    change,
    apply,
    reset: () => { record(); setSaved({}); },
    replace: (next: Settings) => { record(); setSaved(next); },
    canUndo: history.length > 0,
    undo: () => {
      const last = history.at(-1);
      if (!last) return;
      setSaved(last);
      setHistory(history.slice(0, -1));
    },
    pin: (week: string, product: number, discount: number | null) => {
      const rest = without(week, product);
      apply({ ...rest, pins: [...rest.pins, { week_start: week, product_id: product, discount: allowed(discount) }] });
    },
    unpin: (week: string, product: number) => apply(without(week, product)),
    ban: (week: string, product: number) => {
      const rest = without(week, product);
      apply({ ...rest, bans: [...rest.bans, { week_start: week, product_id: product }] });
    },
    /** Out of one week and into another, as one step. */
    move: (from: string, to: string, product: number, discount: number) => {
      if (from === to) return;
      const elsewhere = (item: { product_id: number; week_start: string | null }) =>
        !(item.product_id === product && (item.week_start === from || item.week_start === to));
      apply({
        pins: [...(settings?.pins ?? []).filter(elsewhere), { week_start: to, product_id: product, discount: allowed(discount) }],
        bans: [...(settings?.bans ?? []).filter(elsewhere), { week_start: from, product_id: product }],
      });
    },
  };
}

export type PlannerSettings = ReturnType<typeof useSettings>;
