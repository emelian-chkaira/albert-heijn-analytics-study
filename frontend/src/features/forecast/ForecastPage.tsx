import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import { eurCents } from "../../shared/lib/format";
import { Badge, Card, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { useMeta } from "../catalog";
import { type Risk, useSeries, useWhatIf } from "./api";
import { ForecastChart } from "./components/ForecastChart";
import { StockTable } from "./components/StockTable";
import { WhatIfPanel } from "./components/WhatIfPanel";

export default function ForecastPage() {
  const meta = useMeta();
  const [storeId, setStoreId] = useState(0);
  const [category, setCategory] = useState("");
  const [productId, setProductId] = useState(0);
  const [discount, setDiscount] = useState(20);

  const series = useSeries({
    store_id: storeId || undefined,
    product_id: productId || undefined,
    category: category || undefined,
  });
  const whatIf = useWhatIf();
  // A what-if result belongs to one store and product; forget it when they change.
  useEffect(() => whatIf.reset(), [storeId, productId]); // eslint-disable-line react-hooks/exhaustive-deps

  const products = useMemo(
    () => (meta.data?.products ?? []).filter((p) => !category || p.category === category),
    [meta.data, category],
  );
  const product = meta.data?.products.find((p) => p.id === productId);

  const pickSeries = (risk: Risk) => {
    setStoreId(risk.store_id);
    setCategory(risk.category);
    setProductId(risk.product_id);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <>
      <PageHeader title="Demand forecast">
        Units per week, with the next four weeks predicted. Filter by store, category or product.
      </PageHeader>

      <div className="filters">
        <Select label="Store" value={storeId} onChange={(v) => setStoreId(Number(v))}>
          <option value={0}>All stores</option>
          {meta.data?.stores.map((s) => <option key={s.id} value={s.id}>{s.name}, {s.city}</option>)}
        </Select>
        <Select label="Category" value={category} onChange={(v) => { setCategory(v); setProductId(0); }}>
          <option value="">All categories</option>
          {meta.data?.categories.map((c) => <option key={c}>{c}</option>)}
        </Select>
        <Select label="Product" value={productId} onChange={(v) => setProductId(Number(v))}>
          <option value={0}>All products</option>
          {products.map((p) => <option key={p.id} value={p.id}>{p.name}{p.quantity ? ` (${p.quantity})` : ""}</option>)}
        </Select>
      </div>

      {product && (
        <p className="product-line">
          <strong>{product.name}</strong> · {product.brand}{product.quantity ? ` · ${product.quantity}` : ""} ·{" "}
          {eurCents(product.base_price)}{" "}
          <Badge tone={product.price_source === "open_prices" ? "good" : "warn"}>
            {product.price_source === "open_prices" ? "real shelf price" : "estimated price"}
          </Badge>
          {product.nutriscore && <> · Nutri-Score {product.nutriscore}</>}
          <span className="muted"> · barcode {product.barcode}</span>
        </p>
      )}

      <Card
        title="History and 4-week forecast"
        hint={
          series.data && series.data.series_count > 1
            ? `Sum of ${series.data.series_count} store-product series. The shaded range adds up the individual ranges, so it is wider than the true range of the total.`
            : "The shaded range is where sales should land 8 times out of 10."
        }
      >
        <Loaded query={series}>
          {(data) => (
            <ForecastChart series={data} scenario={whatIf.data} scenarioLabel={`With ${discount}% promotion`} />
          )}
        </Loaded>
      </Card>

      <WhatIfPanel
        enabled={storeId > 0 && productId > 0}
        discount={discount}
        onDiscount={setDiscount}
        onRun={() => whatIf.mutate({ store_id: storeId, product_id: productId, discount: discount / 100 })}
        running={whatIf.isPending}
        error={whatIf.error?.message}
        result={whatIf.data}
      />

      <StockTable storeId={storeId} onPick={pickSeries} />
      <p className="hint">How accurate is this forecast? See <Link to="/quality">Model quality</Link>.</p>
    </>
  );
}
