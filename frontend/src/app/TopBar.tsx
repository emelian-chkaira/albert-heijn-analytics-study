// The bar across the top: who we are, the two tabs, the tour and the colour theme.

import { Link, useNavigate } from "react-router-dom";

import { Logo } from "../shared/ui/Icon";
import { ThemeToggle } from "../shared/ui/ThemeToggle";
import { type Mode, MODES } from "./modes";

export function TopBar({ mode, onMode, onTour }: { mode: Mode; onMode: (mode: Mode) => void; onTour: () => void }) {
  const navigate = useNavigate();
  return (
    <header className="topbar">
      <Link className="brand" to={MODES.find((m) => m.key === mode)!.home}>
        <Logo />
        <span>
          <strong>Albert Heijn Analytics Study</strong>
          <span className="mockup-tag">Unofficial study mock-up</span>
        </span>
      </Link>
      <div className="mode-switch" role="tablist" aria-label="Choose a view">
        {MODES.map((m) => (
          <button key={m.key} type="button" role="tab" aria-selected={m.key === mode} title={m.about}
            className={m.key === mode ? "on" : ""}
            onClick={() => { onMode(m.key); navigate(m.home); }}>
            {m.label}
          </button>
        ))}
      </div>
      <button type="button" className="tour-button" onClick={onTour}>▶ <span className="long">Take the </span>tour</button>
      <ThemeToggle />
    </header>
  );
}
