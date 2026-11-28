// Small building blocks shared by all pages.

import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { WithTerms } from "./Term";

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="page-header">
      <h1>{title}</h1>
      {children && <p>{children}</p>}
    </header>
  );
}

export function Card({ title, hint, children, className = "" }: {
  title?: string; hint?: string; children: ReactNode; className?: string;
}) {
  return (
    <section className={`card ${className}`}>
      {title && <h2><WithTerms text={title} /></h2>}
      {hint && <p className="hint">{hint}</p>}
      {children}
    </section>
  );
}

export function Kpi({ label, value, note, tone }: {
  label: string; value: string; note?: string; tone?: "good" | "bad" | "warn";
}) {
  return (
    <div className="kpi">
      <span className="kpi-label"><WithTerms text={label} /></span>
      <strong className="kpi-value">{value}</strong>
      {note && <span className={`kpi-note ${tone ?? ""}`}>{note}</span>}
    </div>
  );
}

export function Badge({ tone, children }: { tone: string; children: ReactNode }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export function Select({ label, value, onChange, children }: {
  label: string; value: string | number; onChange: (value: string) => void; children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>{children}</select>
    </label>
  );
}

/** Shows a loading or error message until the query has data, then renders it. */
export function Loaded<T>({ query, children }: {
  query: UseQueryResult<T>; children: (data: T) => ReactNode;
}) {
  if (query.isPending) return <p className="state">Loading…</p>;
  if (query.isError) {
    return (
      <p className="state error">
        Could not load data: {query.error.message}. Is the API running on port 8000?
      </p>
    );
  }
  return <>{children(query.data)}</>;
}
