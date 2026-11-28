// A practice file, generated in the browser. Every number is invented; the effects built into
// it are listed so that a reader can check whether the analysis finds them.

import { gaussian, random } from "../../../shared/lib/stats/index.ts";

export const SAMPLE_TRUTH = [
  "A promotion adds about 30% to units sold.",
  "Warm days sell more; each degree adds about 1.5%.",
  "Saturday is the busiest day, Tuesday the quietest.",
  "The station shop sells more units than the other two.",
  "Sales grow slowly across the half year.",
  "The loyalty-app column has no effect at all.",
];

export function sampleCsv(): string {
  const next = random(2026);
  const shops = [{ name: "Station", level: 1.35 }, { name: "Centre", level: 1 }, { name: "Suburb", level: 0.9 }];
  const week = [0.95, 0.8, 0.9, 1, 1.15, 1.35, 0.85];   // Monday first
  const rows = ["date,shop,promotion,temperature,price,units,revenue,loyalty_app_campaign"];
  const start = Date.UTC(2026, 2, 2);
  for (let day = 0; day < 182; day++) {
    const date = new Date(start + day * 86_400_000);
    for (const shop of shops) {
      const promotion = next() < 0.18;
      const app = next() < 0.5;
      const temperature = Math.round((13 + 8 * Math.sin((day / 182) * Math.PI) + gaussian(next, 0, 3)) * 10) / 10;
      const price = promotion ? 1.99 : 2.49;
      const expected = 80 * shop.level * week[(date.getUTCDay() + 6) % 7] * (promotion ? 1.3 : 1)
        * (1 + 0.015 * (temperature - 15)) * (1 + 0.0006 * day);
      const units = Math.max(0, Math.round(expected * Math.exp(gaussian(next, 0, 0.12))));
      rows.push([date.toISOString().slice(0, 10), shop.name, promotion ? "yes" : "no", temperature, price.toFixed(2), units, (units * price).toFixed(2), app ? "on" : "off"].join(","));
    }
  }
  return rows.join("\n");
}
