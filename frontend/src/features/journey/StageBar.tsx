// Where am I on the way from question to decision?

import { Link, useLocation } from "react-router-dom";

import { STAGES, stageOf } from "./stages";
import "./journey.css";

export default function StageBar() {
  const { pathname } = useLocation();
  const current = stageOf(pathname);
  if (!current) return null;
  return (
    <nav className="stagebar" aria-label="Analysis steps">
      <ol>
        {STAGES.map((s) => (
          <li key={s.id} className={s === current ? "now" : s.number < current.number ? "past" : ""}>
            <Link to={s.pages[0].to} aria-current={s === current ? "step" : undefined} title={s.asks}>
              <b>{s.number}</b>
              <span>{s.name}</span>
            </Link>
          </li>
        ))}
      </ol>
    </nav>
  );
}
