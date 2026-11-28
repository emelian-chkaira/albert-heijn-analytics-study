// Plan the next flyers: draft, measure and look ahead in the year.

import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { Loaded, PageHeader } from "../../shared/ui/ui";
import { Analytics } from "./Analytics";
import { type Options, useOptions } from "./api";
import { PlanBoard } from "./PlanBoard";
import { useSettings } from "./useSettings";
import { YearCalendar } from "./YearCalendar";
import "./planner.css";

const TABS = [
  { key: "plan", label: "Plan flyers" },
  { key: "analytics", label: "Promotion analytics" },
  { key: "calendar", label: "Year calendar" },
];

function Planner({ options }: { options: Options }) {
  const planner = useSettings(options.defaults);
  const [params, setParams] = useSearchParams();
  const [week, setWeek] = useState(options.weeks[0]);
  const tab = TABS.find((t) => t.key === params.get("tab"))?.key ?? "plan";
  const open = (key: string) => setParams({ tab: key }, { replace: true });

  return (
    <>
      <div className="segmented planner-tabs" role="tablist" aria-label="Planner sections">
        {TABS.map((t) => (
          <button key={t.key} role="tab" aria-selected={t.key === tab} className={t.key === tab ? "on" : ""} onClick={() => open(t.key)}>
            {t.label}
          </button>
        ))}
      </div>
      {tab === "plan" && <PlanBoard options={options} planner={planner} selected={week} onSelect={setWeek} />}
      {tab === "analytics" && <Analytics options={options} planner={planner} />}
      {tab === "calendar" && (
        <YearCalendar
          options={options} planner={planner}
          onPlanWeek={(start, needed) => {
            if (needed > planner.settings!.weeks) planner.change({ weeks: needed });
            setWeek(start);
            open("plan");
          }}
        />
      )}
    </>
  );
}

export default function PlannerPage() {
  const options = useOptions();
  return (
    <>
      <PageHeader title="Flyer planner">
        Build the coming weeks in four steps: choose a goal, arrange the offers, check them, publish. The numbers move as you do.
      </PageHeader>
      <Loaded query={options}>{(o) => <Planner options={o} />}</Loaded>
    </>
  );
}
