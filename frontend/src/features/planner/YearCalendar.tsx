// The next twelve months of Dutch retail events.

import { longDate, pct, shortDate } from "../../shared/lib/format";
import type { Options, PlanEvent } from "./api";
import type { PlannerSettings } from "./useSettings";

const month = new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric" });

export function YearCalendar({ options, planner, onPlanWeek }: {
  options: Options; planner: PlannerSettings; onPlanWeek: (week: string, weeksNeeded: number) => void;
}) {
  const first = options.weeks[0];
  // A one-off occasion is listed on its day; a longer period when it starts.
  const isDay = (e: PlanEvent) => e.kind === "celebration" || e.kind === "commercial";
  const anchor = (e: PlanEvent) => (isDay(e) ? e.end : e.start < first ? first : e.start);
  const months = new Map<string, PlanEvent[]>();
  for (const event of [...options.events].sort((a, b) => anchor(a).localeCompare(anchor(b)))) {
    const key = month.format(new Date(anchor(event)));
    months.set(key, [...(months.get(key) ?? []), event]);
  }
  // The flyer week of that day, if the forecast reaches it.
  const weekOf = (e: PlanEvent) =>
    options.weeks.findIndex((w) => {
      const last = new Date(w);
      last.setDate(last.getDate() + 6);
      return new Date(anchor(e)) <= last && anchor(e) >= w;
    });

  return (
    <>
      <p className="muted">
        Dates follow Dutch calendar rules; school holidays are the government.nl advisory dates. The demand boosts are
        assumptions you can change under "Event demand boosts" on the Plan tab.
      </p>
      <div className="year">
        {[...months].map(([name, events]) => (
          <section key={name} className="card">
            <h2>{name}</h2>
            {events.map((e) => {
              const index = e.kind === "season" ? -1 : weekOf(e);
              return (
                <article key={`${e.key}-${e.start}`} className={`event-row ${e.kind.replace(" ", "-")}`}>
                  <header>
                    <strong>{e.name}</strong>
                    <span>{isDay(e) ? longDate(e.end) : `${shortDate(e.start)} – ${longDate(e.end)}`}</span>
                  </header>
                  {e.lift > 0 && <p className="small">Assumed boost +{pct(planner.settings!.event_lifts[e.key] ?? e.lift)}: {e.products.slice(0, 6).join(", ") || "no matching product"}{e.products.length > 6 ? "…" : ""}</p>}
                  {e.tip && <p className="muted small">{e.tip}</p>}
                  {index >= 0 && <button onClick={() => onPlanWeek(options.weeks[index], index + 1)}>Plan this week</button>}
                </article>
              );
            })}
          </section>
        ))}
      </div>
    </>
  );
}
