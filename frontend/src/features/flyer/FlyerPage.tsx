// One flyer, two readers: the shopper sees deals, the planner sees why they were chosen.

import { useSearchParams } from "react-router-dom";

import { Loaded, PageHeader } from "../../shared/ui/ui";
import { useMeta } from "../catalog";
import { useFlyer } from "./api";
import PlannerView from "./planner/PlannerView";
import ShopperFlyer from "./shopper/ShopperFlyer";
import "./flyer.css";

const VIEWS = [
  { key: "shopper", label: "Shopper view", intro: "Next week's flyer the way a customer would browse it." },
  { key: "planner", label: "Planner view", intro: "Why each product and discount was chosen, with the expected effect." },
];

export default function FlyerPage() {
  const flyer = useFlyer();
  const meta = useMeta();
  const [params, setParams] = useSearchParams();
  const view = VIEWS.find((v) => v.key === params.get("view")) ?? VIEWS[0];

  return (
    <div className="bonus-theme">
      <div className="flyer-head">
        <PageHeader title="Weekly flyer">{view.intro}</PageHeader>
        <div className="segmented" role="tablist" aria-label="Flyer view">
          {VIEWS.map((v) => (
            <button
              key={v.key} role="tab" aria-selected={v === view} className={v === view ? "on" : ""}
              onClick={() => setParams({ view: v.key }, { replace: true })}
            >
              {v.label}
            </button>
          ))}
        </div>
      </div>
      <Loaded query={flyer}>
        {(f) => (view.key === "planner"
          ? <PlannerView flyer={f} />
          : <Loaded query={meta}>{(m) => <ShopperFlyer flyer={f} products={m.products} stores={m.stores} />}</Loaded>)}
      </Loaded>
    </div>
  );
}
