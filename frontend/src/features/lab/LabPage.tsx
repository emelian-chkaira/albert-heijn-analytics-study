import { useState } from "react";
import { useSearchParams } from "react-router-dom";

import { Card, Loaded, PageHeader, Select } from "../../shared/ui/ui";
import { type Dataset, useDatasets } from "../explore/api";
import { type Analysis, type Inputs, type Param, type Run, useAddPin, useAnalyses, useResult } from "./api";
import { defaultInputs, fits } from "./defaults";
import { ResultView } from "./ResultView";

function Field({ param, dataset, value, onChange }: {
  param: Param; dataset: Dataset; value: Inputs[string] | undefined; onChange: (v: Inputs[string]) => void;
}) {
  if (param.type === "number") {
    return (
      <label className="field">
        <span>{param.label}</span>
        <input type="number" step="any" value={String(value ?? "")} onChange={(e) => onChange(Number(e.target.value))} />
      </label>
    );
  }
  if (param.type === "choice") {
    return (
      <Select label={param.label} value={String(value ?? "")} onChange={onChange}>
        {param.choices.map((c) => <option key={c}>{c}</option>)}
      </Select>
    );
  }
  const columns = dataset.columns.filter((c) => fits(param, c));
  if (param.type === "columns") {
    const chosen = Array.isArray(value) ? value : [];
    return (
      <fieldset className="checks">
        <legend>{param.label}</legend>
        {columns.map((c) => (
          <label key={c.name} className="check">
            <input
              type="checkbox"
              checked={chosen.includes(c.name)}
              onChange={(e) => onChange(e.target.checked ? [...chosen, c.name] : chosen.filter((n) => n !== c.name))}
            />
            {c.name}
          </label>
        ))}
      </fieldset>
    );
  }
  return (
    <Select label={param.label} value={String(value ?? "")} onChange={onChange}>
      <option value="">Choose…</option>
      {columns.map((c) => <option key={c.name}>{c.name}</option>)}
    </Select>
  );
}

function Runner({ analysis, datasets }: { analysis: Analysis; datasets: Dataset[] }) {
  const [datasetKey, setDatasetKey] = useState(analysis.dataset);
  const dataset = datasets.find((d) => d.key === datasetKey) ?? datasets[0];
  const [inputs, setInputs] = useState<Inputs>(() => ({ ...analysis.example }));
  const [run, setRun] = useState<Run | null>(null);
  const result = useResult(run);
  const pin = useAddPin();

  return (
    <>
      <Card title={analysis.title} hint={analysis.description}>
        <div className="filters">
          <Select label="Dataset" value={datasetKey} onChange={(v) => {
            setDatasetKey(v);
            setInputs(defaultInputs(analysis, v, datasets.find((d) => d.key === v)?.columns ?? []));
            setRun(null);
          }}>
            {datasets.map((d) => <option key={d.key} value={d.key}>{d.title}{d.key === analysis.dataset ? " (suggested)" : ""}</option>)}
          </Select>
          {analysis.params.map((p) => (
            <Field key={p.name} param={p} dataset={dataset} value={inputs[p.name]} onChange={(v) => setInputs((i) => ({ ...i, [p.name]: v }))} />
          ))}
        </div>
        <div className="filters">
          <button className="primary" disabled={result.isFetching} onClick={() => { pin.reset(); setRun({ key: analysis.key, dataset: datasetKey, inputs }); }}>
            {result.isFetching ? "Running…" : "Run analysis"}
          </button>
          {run && result.data && (
            <button disabled={pin.isPending || pin.isSuccess} onClick={() => pin.mutate({ title: analysis.title, dataset: run.dataset, analysis: run.key, inputs: run.inputs })}>
              {pin.isSuccess ? "Pinned to dashboard" : "Pin to dashboard"}
            </button>
          )}
        </div>
        {pin.error && <p className="state error">{pin.error.message}</p>}
        {result.error && <p className="state error">{result.error.message}</p>}
      </Card>
      {result.data && (
        <div className="data-main" data-tour="lab-result"><ResultView result={result.data} /></div>
      )}
    </>
  );
}

export default function LabPage() {
  const analyses = useAnalyses();
  const datasets = useDatasets();
  const [params, setParams] = useSearchParams();   // the open analysis can be linked to
  const key = params.get("analysis") ?? "price_elasticity";
  const setKey = (next: string) => setParams({ analysis: next }, { replace: true });

  return (
    <>
      <PageHeader title="Analytics lab">
        Statistics, regression, churn prediction, clustering, pricing and assortment analyses. Each one is pre-filled, so you can run it straight away and then change the inputs.
      </PageHeader>
      <Loaded query={analyses}>
        {(items) => {
          const selected = items.find((a) => a.key === key) ?? items[0];
          const categories = [...new Set(items.map((a) => a.category))];
          return (
            <div className="data-layout">
              <nav className="data-tables" aria-label="Analyses">
                {categories.map((category) => (
                  <div key={category} className="group">
                    <h3>{category}</h3>
                    {items.filter((a) => a.category === category).map((a) => (
                      <button key={a.key} className={a.key === selected.key ? "active" : ""} onClick={() => setKey(a.key)}>
                        {a.title}
                      </button>
                    ))}
                  </div>
                ))}
              </nav>
              <div className="data-main">
                <Loaded query={datasets}>
                  {(sets) => <Runner key={selected.key} analysis={selected} datasets={sets} />}
                </Loaded>
              </div>
            </div>
          );
        }}
      </Loaded>
    </>
  );
}
