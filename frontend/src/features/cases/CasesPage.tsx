// Decisions worked from start to finish, each ready to print.

import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../../shared/ui/ui";
import { VIEWS } from "./cases";
import { CASES } from "./catalogue";
import "./cases.css";

export default function CasesPage() {
  const { id } = useParams();
  const info = CASES.find((c) => c.id === id);
  if (info) {
    const View = VIEWS[info.id];
    return <View key={info.id} info={info} />;
  }
  return (
    <>
      <PageHeader title="Case studies">
        Five questions a retailer would really ask, each answered with a recommendation, the evidence, the limits and
        what to do next. The figures are calculated live from the study data.
      </PageHeader>
      <ul className="case-list">
        {CASES.map((c, i) => (
          <li key={c.id}>
            <Link to={`/cases/${c.id}`}>
              <span className="muted small">Case {i + 1} · {c.asker}</span>
              <strong>{c.question}</strong>
              <span className="muted small">{c.skills}</span>
              <b>Read the case →</b>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
