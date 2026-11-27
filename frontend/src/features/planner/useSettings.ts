// The planner's choices, remembered in this browser, and the actions that change them.

import { usePersisted } from "../../shared/lib/usePersisted";
import type { Settings } from "./api";

export function useSettings(defaults: Settings | undefined) {
  const [saved, setSaved] = usePersisted<Partial<Settings>>("gi-planner", {});
  const settings: Settings | undefined = defaults && { ...defaults, ...saved };

  const change = (patch: Partial<Settings>) => setSaved((current) => ({ ...current, ...patch }));
  const without = (week: string, product: number) => ({
    pins: (settings?.pins ?? []).filter((p) => !(p.week_start === week && p.product_id === product)),
    bans: (settings?.bans ?? []).filter((b) => !(b.week_start === week && b.product_id === product)),
  });

  return {
    settings,
    change,
    reset: () => setSaved({}),
    replace: (next: Settings) => setSaved(next),
    pin: (week: string, product: number, discount: number | null) => {
      const rest = without(week, product);
      change({ ...rest, pins: [...rest.pins, { week_start: week, product_id: product, discount }] });
    },
    unpin: (week: string, product: number) => change(without(week, product)),
    ban: (week: string, product: number) => {
      const rest = without(week, product);
      change({ ...rest, bans: [...rest.bans, { week_start: week, product_id: product }] });
    },
  };
}

export type PlannerSettings = ReturnType<typeof useSettings>;
