import { Link } from "react-router-dom";

import { Loaded, PageHeader } from "../../shared/ui/ui";
import { type Pin, useDeletePin, usePins, useResult } from "../lab/api";
import { ResultView } from "../lab/ResultView";

function PinnedItem({ pin, onRemove }: { pin: Pin; onRemove: () => void }) {
  const result = useResult({ key: pin.analysis, dataset: pin.dataset, inputs: pin.inputs });
  return (
    <section className="pinned">
      <h2 className="section">{pin.title}</h2>
      <p className="hint">
        Dataset {pin.dataset} · recalculated from current data · <button className="link" onClick={onRemove}>Unpin</button>
      </p>
      <Loaded query={result}>{(data) => <ResultView result={data} />}</Loaded>
    </section>
  );
}

export default function DashboardPage() {
  const pins = usePins();
  const remove = useDeletePin();
  return (
    <>
      <PageHeader title="My dashboard">The analyses you pinned, recalculated every time you open the page.</PageHeader>
      <Loaded query={pins}>
        {(items) =>
          items.length === 0 ? (
            <p className="state">Nothing pinned yet. Run something in the <Link to="/lab">Analytics lab</Link> and choose “Pin to dashboard”.</p>
          ) : (
            <>{items.map((p) => <PinnedItem key={p.id} pin={p} onRemove={() => remove.mutate(p.id)} />)}</>
          )
        }
      </Loaded>
    </>
  );
}
