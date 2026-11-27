import { useNavigate } from "react-router-dom";
import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis, ZAxis } from "recharts";

import { segmentColor } from "../../../shared/lib/format";
import { Card, Loaded } from "../../../shared/ui/ui";
import { type ScatterPoint, type Segment, useSegmentMap } from "../api";

export function SegmentMap({ segments }: { segments: Segment[] }) {
  const points = useSegmentMap();
  const navigate = useNavigate();

  return (
    <Card
      title="Segment map"
      hint="Every dot is a customer. Customers who shop alike sit close together (16 behaviour measures compressed to 2 axes with PCA). Click a dot to open the customer."
    >
      <Loaded query={points}>
        {(all) => (
          <>
            <div className="legend">
              {segments.map((s) => (
                <span key={s.id}><i style={{ background: segmentColor(s.id) }} />{s.name}</span>
              ))}
            </div>
            <ResponsiveContainer width="100%" height={420}>
              <ScatterChart margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                <CartesianGrid stroke="var(--line)" />
                <XAxis type="number" dataKey="x" tick={false} axisLine={false} name="Axis 1" />
                <YAxis type="number" dataKey="y" tick={false} axisLine={false} width={8} name="Axis 2" />
                <ZAxis range={[18, 18]} />
                <Tooltip
                  cursor={false}
                  content={({ payload }) => {
                    const point = payload?.[0]?.payload as ScatterPoint | undefined;
                    if (!point) return null;
                    const segment = segments.find((s) => s.id === point.segment_id);
                    return <div className="tip">Customer {point.customer_id} · {segment?.name}</div>;
                  }}
                />
                {segments.map((s) => (
                  <Scatter
                    key={s.id}
                    data={all.filter((p) => p.segment_id === s.id)}
                    fill={segmentColor(s.id)}
                    fillOpacity={0.65}
                    isAnimationActive={false}
                    onClick={(point: unknown) => navigate(`/customers/${(point as ScatterPoint).customer_id}`)}
                  />
                ))}
              </ScatterChart>
            </ResponsiveContainer>
          </>
        )}
      </Loaded>
    </Card>
  );
}
