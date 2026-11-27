import { useNavigate, useParams } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, Cell, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { eur, eurCents, num, signedPct } from "../../shared/lib/format";
import { Badge, Card, Loaded, PageHeader } from "../../shared/ui/ui";
import { type Branch, useBranches } from "./api";
import { BranchDetailView } from "./BranchDetailView";

const CATCHMENT_LABEL: Record<string, string> = {
  metropolitan: "Metropolitan", student: "Student city", family: "Family suburb", regional: "Regional centre",
};

function BranchTable({ branches, selected, onSelect }: { branches: Branch[]; selected?: number; onSelect: (id: number) => void }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Branch</th><th>Type</th><th className="right">Revenue (4 wk)</th><th className="right">Trend</th>
            <th className="right">Basket</th><th className="right">Spend index</th><th>Alerts</th>
          </tr>
        </thead>
        <tbody>
          {branches.map((b) => (
            <tr key={b.id} className={`clickable ${b.id === selected ? "selected" : ""}`} onClick={() => onSelect(b.id)}>
              <td><strong>{b.city}</strong><br /><small className="muted">{b.top_segment}</small></td>
              <td>{CATCHMENT_LABEL[b.catchment] ?? b.catchment}</td>
              <td className="right">{eur(b.revenue_4w)}</td>
              <td className={`right ${b.growth >= 0 ? "good" : "bad"}`}>{signedPct(b.growth)}</td>
              <td className="right">{eurCents(b.avg_basket)}</td>
              <td className="right">{b.spend_index}</td>
              <td>
                {b.stockout_risks > 0 && <Badge tone="bad">{b.stockout_risks} may run out</Badge>}{" "}
                {b.overstocks > 0 && <Badge tone="warn">{b.overstocks} surplus</Badge>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function BranchesPage() {
  const branches = useBranches();
  const { id } = useParams();
  const navigate = useNavigate();
  const selected = id ? Number(id) : undefined;

  return (
    <>
      <PageHeader title="Branches">
        Every branch next to the network: how it sells, who shops there, and what to do this week. Spend index compares revenue per customer with the network (100 = average). Branch types and customer mixes are simulation assumptions.
      </PageHeader>
      <Loaded query={branches}>
        {(list) => {
          const chart = list.map((b) => ({ city: b.city, index: b.spend_index, id: b.id }));
          return (
            <>
              <Card title="Revenue per customer against the network" hint="100 = network average. Family suburbs spend more per customer because their shoppers buy bigger baskets.">
                <ResponsiveContainer width="100%" height={240}>
                  <BarChart data={chart} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--line)" />
                    <XAxis dataKey="city" interval={0} tick={{ fontSize: 12 }} angle={-40} textAnchor="end" height={64} />
                    <YAxis width={36} domain={[0, "dataMax + 10"]} />
                    <ReferenceLine y={100} stroke="var(--muted)" strokeDasharray="4 4" />
                    <Tooltip formatter={(v: number) => [v, "Spend index"]} />
                    <Bar dataKey="index" radius={[2, 2, 0, 0]} isAnimationActive={false} onClick={(d: unknown) => navigate(`/branches/${(d as { id: number }).id}`)}>
                      {chart.map((c) => <Cell key={c.id} fill={c.id === selected ? "var(--accent)" : "var(--muted-soft)"} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </Card>
              <div className="split balanced">
                <Card title="All branches" hint={`${list.length} real Albert Heijn stores. Click one for the full analysis. Customers: ${num(list.reduce((s, b) => s + b.customers, 0))} simulated.`}>
                  <BranchTable branches={list} selected={selected} onSelect={(branchId) => navigate(`/branches/${branchId}`)} />
                </Card>
                <div>
                  {selected ? <BranchDetailView id={selected} /> : <Card><p className="state">Select a branch to see its analysis.</p></Card>}
                </div>
              </div>
            </>
          );
        }}
      </Loaded>
    </>
  );
}

