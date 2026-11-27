import { Loaded, PageHeader } from "../../shared/ui/ui";
import { useSegments } from "./api";
import { CategoryHeatTable } from "./components/CategoryHeatTable";
import { SegmentCard } from "./components/SegmentCard";
import { SegmentMap } from "./components/SegmentMap";

export default function SegmentsPage() {
  const segments = useSegments();
  return (
    <>
      <PageHeader title="Customer segments">
        Customers grouped by their weekly shopping behaviour. The groups were found by the
        algorithm, not defined by hand; the names describe what makes each group different.
      </PageHeader>
      <Loaded query={segments}>
        {(list) => (
          <>
            <div className="segment-grid">
              {list.map((s) => <SegmentCard key={s.id} segment={s} />)}
            </div>
            <SegmentMap segments={list} />
            <CategoryHeatTable segments={list} />
          </>
        )}
      </Loaded>
    </>
  );
}
