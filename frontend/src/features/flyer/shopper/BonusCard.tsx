// A pretend loyalty card for the previewed shopper. The bars are decoration, not a real code.

export function BonusCard({ customerId, segment, branch }: { customerId: number; segment: string; branch: string }) {
  const digits = `2620 ${String(customerId).padStart(4, "0")} ${String(customerId * 7919 % 10000).padStart(4, "0")}`;
  return (
    <div className="bonus-card">
      <header><strong>Study practice card</strong><span>PRACTICE</span></header>
      <div className="bars-code" aria-hidden="true">
        {Array.from({ length: 42 }, (_, i) => <i key={i} style={{ width: 1 + ((customerId * (i + 3) * 31) % 4) }} />)}
      </div>
      <p>{digits}</p>
      <small>Shopper #{customerId} · {segment} · {branch}</small>
    </div>
  );
}
