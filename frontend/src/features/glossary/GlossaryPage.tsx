// Every term the app uses, searchable, in one place.

import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import { GLOSSARY, type TermGroup } from "../../shared/lib/glossary";
import { PageHeader } from "../../shared/ui/ui";
import "./glossary.css";

const GROUPS: TermGroup[] = ["Describing data", "Testing", "Modelling", "Forecasting", "Customers", "Retail"];

export default function GlossaryPage() {
  const [search, setSearch] = useState("");
  const { hash } = useLocation();
  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ block: "center" });
  }, [hash]);

  const wanted = search.trim().toLowerCase();
  const found = GLOSSARY.filter((t) => !wanted || `${t.name} ${t.meaning} ${t.read}`.toLowerCase().includes(wanted));
  return (
    <>
      <PageHeader title="Glossary">
        {GLOSSARY.length} terms in plain words: what each means, how to read it and where people go wrong. Underlined
        words anywhere in the app open the same explanation.
      </PageHeader>
      <label className="field grow">
        <span>Search</span>
        <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="p-value, elasticity, retention…" />
      </label>
      {!found.length && <p className="state">No term matches “{search}”.</p>}
      {GROUPS.map((group) => {
        const terms = found.filter((t) => t.group === group);
        if (!terms.length) return null;
        return (
          <section key={group} className="card">
            <h2>{group}</h2>
            <dl className="glossary">
              {terms.map((t) => (
                <div key={t.id} id={t.id} className={hash === `#${t.id}` ? "found" : ""}>
                  <dt>{t.name}</dt>
                  <dd>{t.meaning}</dd>
                  <dd><b>How to read it:</b> {t.read}</dd>
                  {t.formula && <dd className="formula">{t.formula}</dd>}
                  {t.trap && <dd className="warn"><b>Watch out:</b> {t.trap}</dd>}
                </div>
              ))}
            </dl>
          </section>
        );
      })}
    </>
  );
}
