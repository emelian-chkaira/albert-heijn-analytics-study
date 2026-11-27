// Put next week's draft in front of shoppers, or take it back.

import { Link } from "react-router-dom";

import { longDate } from "../../shared/lib/format";
import { usePublish, usePublished, useWithdraw } from "./api";
import type { PlannerSettings } from "./useSettings";

export function Publish({ planner }: { planner: PlannerSettings }) {
  const published = usePublished();
  const publish = usePublish();
  const withdraw = useWithdraw();
  const live = published.data;

  return (
    <div className="publish">
      <p>
        {live
          ? <>Shoppers see a published draft ({live.items.length} offers, {longDate(live.published_at)}). Changes you make now are not live until you publish again. <Link to="/flyer">Open the shopper flyer</Link></>
          : "Shoppers see the standard flyer. Publish this draft to replace it."}
      </p>
      <button className="primary" disabled={publish.isPending} onClick={() => publish.mutate(planner.settings!)}>
        {live ? "Publish again" : "Publish to shopper flyer"}
      </button>
      {live && <button disabled={withdraw.isPending} onClick={() => withdraw.mutate()}>Withdraw</button>}
      {(publish.error || withdraw.error) && <p className="state error">{(publish.error ?? withdraw.error)!.message}</p>}
    </div>
  );
}
