// A guided walk through the app: it opens the page, lights up the part it talks about and explains it.

import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { Logo } from "../../shared/ui/Icon";
import { STEPS } from "./steps";
import "./tour.css";

interface Box { top: number; left: number; width: number; height: number }
const GAP = 14;
const PAD = 8;

/** Where the highlighted element is. Keeps looking, because pages load and move. */
function useBox(selector: string | undefined, path: string): Box | undefined {
  const [box, setBox] = useState<Box>();

  useEffect(() => {
    setBox(undefined);
    if (!selector) return;
    let scrolled = false;
    let last = "";
    const measure = () => {
      const element = document.querySelector(selector);
      if (!element) return;
      if (!scrolled) {
        scrolled = true;
        element.scrollIntoView({ block: element.clientHeight > window.innerHeight / 2 ? "start" : "center" });
      }
      const r = element.getBoundingClientRect();
      const top = Math.max(r.top - PAD, 4);
      const next = {
        top,
        left: Math.max(r.left - PAD, 4),
        width: Math.min(r.width + PAD * 2, window.innerWidth - 8),
        height: Math.max(Math.min(r.bottom + PAD, window.innerHeight * 0.6) - top, 40),
      };
      const key = JSON.stringify(next);
      if (key !== last) {
        last = key;
        setBox(next);
      }
    };
    measure();
    const timer = window.setInterval(measure, 150);
    return () => window.clearInterval(timer);
  }, [selector, path]);

  return box;
}

export default function Tour({ onClose }: { onClose: () => void }) {
  const [index, setIndex] = useState(0);
  const step = STEPS[index];
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const dialog = useRef<HTMLDialogElement>(null);
  const card = useRef<HTMLDivElement>(null);
  const forward = useRef<HTMLButtonElement>(null);
  const box = useBox(step.target, pathname);
  const [place, setPlace] = useState<{ top: number; left: number }>();
  const last = index === STEPS.length - 1;

  const go = (to: number) => {
    const next = Math.min(Math.max(to, 0), STEPS.length - 1);
    setIndex(next);
    const path = STEPS[next].path;
    if (path) navigate(path);
  };

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);
  useEffect(() => { forward.current?.focus({ preventScroll: true }); }, [index]);

  // Put the card under the highlighted part, or above it, or at the bottom of the screen.
  useLayoutEffect(() => {
    const el = card.current;
    if (!el || !box) {
      setPlace(undefined);
      return;
    }
    const { offsetWidth: w, offsetHeight: h } = el;
    const below = box.top + box.height + GAP;
    const above = box.top - GAP - h;
    setPlace({
      top: below + h < window.innerHeight ? below : above > 0 ? above : window.innerHeight - h - GAP,
      left: Math.min(Math.max(box.left, GAP), Math.max(window.innerWidth - w - GAP, GAP)),
    });
  }, [box, index]);

  return (
    <dialog
      ref={dialog} className={box ? "tour" : "tour dim"} aria-labelledby="tour-title" onCancel={onClose}
      onKeyDown={(e) => {
        if (e.key === "ArrowRight") go(index + 1);
        if (e.key === "ArrowLeft") go(index - 1);
      }}
    >
      {box && <div className="spotlight" style={box} aria-hidden="true" />}
      <div ref={card} className={place ? "tour-card placed" : "tour-card"} style={place}>
        {index === 0 && <div className="tour-brand"><Logo /><strong>Albert Heijn Analytics Study</strong></div>}
        <span className="tour-count">{index === 0 ? "A learning project" : `Stop ${index} of ${STEPS.length - 1}`}</span>
        <h2 id="tour-title">{step.title}</h2>
        <p>{step.body}</p>
        {step.statistics && <p className="tour-stats"><strong>Statistics at work:</strong> {step.statistics}</p>}
        <div className="tour-dots" aria-hidden="true">
          {STEPS.map((s, i) => <i key={s.title} className={i === index ? "on" : ""} />)}
        </div>
        <div className="tour-actions">
          <button onClick={onClose}>{index === 0 ? "Explore on my own" : "End tour"}</button>
          <span />
          {index > 0 && <button onClick={() => go(index - 1)}>Back</button>}
          <button ref={forward} className="primary" onClick={() => (last ? onClose() : go(index + 1))}>
            {index === 0 ? "Start the tour" : last ? "Finish" : "Next"}
          </button>
        </div>
      </div>
    </dialog>
  );
}
