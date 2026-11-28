// The collapsible "how to read this page" panel.

import { Link, useLocation } from "react-router-dom";

import { usePersisted } from "../../shared/lib/usePersisted";
import { Term } from "../../shared/ui/Term";
import { GUIDES } from "./guides";
import { section } from "./stages";
import "./journey.css";

export default function PageGuide({ mode }: { mode: "analytics" | "learn" }) {
  const { pathname } = useLocation();
  // Open while learning (except on a phone), folded away while working. Each tab remembers its own.
  const [open, setOpen] = usePersisted(
    mode === "learn" ? "study-guide-open" : "study-guide-open-analytics",
    mode === "learn" && window.innerWidth > 640,
  );
  const guide = GUIDES[section(pathname)];
  if (!guide) return null;
  return (
    <aside className="guide" aria-label="How to read this page">
      <button type="button" className="guide-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span className="guide-mark" aria-hidden="true">?</span>
        <span><b>This page answers:</b> {guide.answers}</span>
        <i>{open ? "Hide help" : "Show help"}</i>
      </button>
      {open && (
        <div className="guide-body">
          <div>
            <h3>How to read it</h3>
            <ul>{guide.read.map((line) => <li key={line}>{line}</li>)}</ul>
          </div>
          <div>
            <h3>What can fool you</h3>
            <p>{guide.trap}</p>
          </div>
          <div>
            <h3>Words used here</h3>
            <p className="guide-terms">{guide.terms.map((id) => <Term key={id} id={id} />)}</p>
            {guide.next && <p><Link to={guide.next.to}>Next: {guide.next.label} →</Link></p>}
          </div>
        </div>
      )}
    </aside>
  );
}
