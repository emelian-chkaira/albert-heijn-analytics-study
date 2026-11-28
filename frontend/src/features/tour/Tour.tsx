// An interactive walk through the app. A spotlight glides to each control, an animated arrow
// follows it (also while scrolling), and the visitor can use the highlighted control for real.

import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import { Logo } from "../../shared/ui/Icon";
import { along, type Arrow, arrowBetween, ease, placeCard, type Rect } from "./geometry";
import { STEPS, type Step } from "./steps";
import "./tour.css";

const PAD = 8;
const CHAPTERS = [...new Set(STEPS.map((s) => s.chapter))];

function find(step: Step): HTMLElement | null {
  if (!step.target) return null;
  return document.querySelector<HTMLElement>(step.target)
    ?? (step.fallback ? document.querySelector<HTMLElement>(step.fallback) : null);
}

function bringIntoView(element: HTMLElement, behavior: ScrollBehavior) {
  element.scrollIntoView({ block: "nearest", inline: "center", behavior: "auto" });
  const phone = window.innerWidth <= 700;
  if (!phone && element.closest(".topbar")) return;   // the top bar never scrolls away
  const r = element.getBoundingClientRect();
  // A wide block with no room beside it or under it goes up, so the card fits below it.
  const cramped = !phone && Math.max(r.left, window.innerWidth - r.right) < 400 && window.innerHeight - r.bottom < 380;
  const wanted = phone ? 90 : cramped ? 80 : Math.max((window.innerHeight - r.height) / 2 - 60, 80);
  const under = phone ? 60 : 72;   // below this line a target is hidden by the top bar
  if (r.top < under || r.bottom > window.innerHeight * 0.72 || (cramped && r.top > 100)) window.scrollBy({ top: r.top - wanted, behavior });
}

const place = (el: HTMLElement | null, r: Rect) => {
  if (el) Object.assign(el.style, { transform: `translate(${r.x}px, ${r.y}px)`, width: `${Math.max(r.w, 0)}px`, height: `${Math.max(r.h, 0)}px` });
};

/** Nobody can scroll while the tour runs, so the highlighted parts stay put. */
function useScrollLock() {
  useEffect(() => {
    document.documentElement.classList.add("tour-locked");
    const stop = (event: Event) => {
      // The tour's own card may scroll on a small screen, and a slider must still be draggable.
      if (event.target instanceof Element && event.target.closest(".tour-card, input[type=range]")) return;
      event.preventDefault();
    };
    window.addEventListener("wheel", stop, { passive: false });
    window.addEventListener("touchmove", stop, { passive: false });
    return () => {
      document.documentElement.classList.remove("tour-locked");
      window.removeEventListener("wheel", stop);
      window.removeEventListener("touchmove", stop);
    };
  }, []);
}

/** Redraws spotlight, card and arrow on every frame, so they follow whatever the page does. */
function useFollow(step: Step) {
  const hole = useRef<Rect>();
  const cardAt = useRef<Rect>();
  const card = useRef<HTMLDivElement>(null);
  const ring = useRef<HTMLDivElement>(null);
  const shades = useRef<(HTMLDivElement | null)[]>([]);
  const svg = useRef<SVGSVGElement>(null);

  useEffect(() => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let seen: HTMLElement | null = null;
    let scrolledAt = 0;
    let frame = 0;

    const draw = () => {
      const vw = document.documentElement.clientWidth;
      const vh = window.innerHeight;
      const element = find(step);
      if (element) {
        // Scroll to a new target, and back to it if the page moved it off the screen.
        const r = element.getBoundingClientRect();
        const small = r.height < vh * 0.6;   // a small target must be wholly visible
        const off = small ? r.top < -1 || r.bottom > vh + 1 : r.bottom < 40 || r.top > vh - 40;
        const lost = off && performance.now() - scrolledAt > 900;
        if (element !== seen || lost) {
          seen = element;
          scrolledAt = performance.now();
          bringIntoView(element, calm ? "auto" : "smooth");
        }
      }
      const share = calm || document.hidden ? 1 : 0.2;

      let target: Rect | undefined;
      if (element) {
        const r = element.getBoundingClientRect();
        const x = Math.max(r.left - PAD, 2);
        const y = Math.max(r.top - PAD, 2);
        target = { x, y, w: Math.min(r.right + PAD, vw - 2) - x, h: Math.max(Math.min(r.bottom + PAD, vh - 2) - y, 0) };
      }
      hole.current = ease(hole.current, target ?? { x: vw / 2, y: vh / 2, w: 0, h: 0 }, share);
      // Whole pixels, so no hairline shows where two shades meet.
      const g = hole.current;
      const h = { x: Math.round(g.x), y: Math.round(g.y), w: Math.round(g.w), h: Math.round(g.h) };

      // Four invisible panes block clicks around the hole; the ring's shadow does the dimming,
      // as one shape, so there are no seams.
      const [top, bottom, left, right] = shades.current;
      place(top, { x: 0, y: 0, w: vw, h: h.y });
      place(bottom, { x: 0, y: h.y + h.h, w: vw, h: vh - h.y - h.h });
      place(left, { x: 0, y: h.y, w: h.x, h: h.h });
      place(right, { x: h.x + h.w, y: h.y, w: vw - h.x - h.w, h: h.h });
      place(ring.current, h);
      if (ring.current) ring.current.style.borderColor = target ? "" : "transparent";

      const box = card.current;
      if (box) {
        const wanted = placeCard(target, box.offsetWidth, box.offsetHeight, vw, vh);
        cardAt.current = ease(cardAt.current, wanted, share);
        box.style.transform = `translate(${cardAt.current.x}px, ${cardAt.current.y}px)`;
      }

      const arrow: Arrow | undefined = target && cardAt.current
        ? arrowBetween({ ...cardAt.current, w: box?.offsetWidth ?? 0, h: box?.offsetHeight ?? 0 }, h)
        : undefined;
      const drawing = svg.current;
      if (!drawing) return;
      drawing.style.opacity = arrow ? "1" : "0";
      if (!arrow) return;
      const { from, bend, to } = arrow;
      const d = `M${from.x} ${from.y} Q${bend.x} ${bend.y} ${to.x} ${to.y}`;
      drawing.querySelectorAll("path.line").forEach((p) => p.setAttribute("d", d));
      const angle = (Math.atan2(to.y - bend.y, to.x - bend.x) * 180) / Math.PI;
      const nudge = calm ? 0 : Math.sin(performance.now() / 180) * 5;   // the head taps at the target
      drawing.querySelector(".head")?.setAttribute("transform", `translate(${to.x} ${to.y}) rotate(${angle}) translate(${nudge} 0)`);
      const dot = along(arrow, calm ? 1 : (performance.now() % 1300) / 1300);
      drawing.querySelector(".runner")?.setAttribute("cx", String(dot.x));
      drawing.querySelector(".runner")?.setAttribute("cy", String(dot.y));
    };

    const loop = () => {
      draw();
      frame = requestAnimationFrame(loop);
    };
    loop();
    const backup = window.setInterval(draw, 250);   // browsers pause frames in background tabs
    return () => {
      cancelAnimationFrame(frame);
      window.clearInterval(backup);
    };
  }, [step]);

  return { card, ring, shades, svg };
}

export default function Tour({ onClose }: { onClose: () => void }) {
  const [index, setIndex] = useState(0);
  const [done, setDone] = useState(false);
  const step = STEPS[index];
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const forward = useRef<HTMLButtonElement>(null);
  const { card, ring, shades, svg } = useFollow(step);
  const last = index === STEPS.length - 1;
  useScrollLock();
  const waiting = step.action && !done;

  const go = (to: number) => {
    const next = Math.min(Math.max(to, 0), STEPS.length - 1);
    setDone(false);
    setIndex(next);
    const path = STEPS[next].path;
    if (path && path !== pathname) navigate(path);
  };
  const goRef = useRef(go);
  goRef.current = go;

  useEffect(() => { forward.current?.focus({ preventScroll: true }); }, [index]);

  // Notice when the visitor does what the stop asks for.
  useEffect(() => {
    const action = step.action;
    if (!action) return;
    let timer = 0;
    const heard = (event: Event) => {
      if (!(event.target instanceof Element) || !step.target || !event.target.closest(step.target)) return;
      // In a group of controls, a click on the gap between them does not count.
      if (action.on === "click" && !event.target.closest("a, button")) return;
      setDone(true);
      if (action.auto) {
        window.clearTimeout(timer);
        timer = window.setTimeout(() => goRef.current(index + 1), 650);
      }
    };
    document.addEventListener(action.on, heard, true);
    return () => {
      document.removeEventListener(action.on, heard, true);
      window.clearTimeout(timer);
    };
  }, [step, index]);

  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
      // Arrow keys belong to sliders and menus when one of those has the focus.
      if (event.target instanceof Element && event.target.closest("input, select, textarea")) return;
      if (event.key === "ArrowRight") goRef.current(index + 1);
      if (event.key === "ArrowLeft") goRef.current(index - 1);
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [index, onClose]);

  return (
    <div className="tour">
      {[0, 1, 2, 3].map((i) => <div key={i} className="tour-shade" ref={(el) => { shades.current[i] = el; }} />)}
      <div ref={ring} className={waiting ? "tour-ring waiting" : "tour-ring"} aria-hidden="true" />
      <svg ref={svg} className="tour-arrow" aria-hidden="true">
        <path className="line halo" />
        <path className="line flow" />
        <path className="head" d="M2 0 L-16 -10 L-11 0 L-16 10 Z" />
        <circle className="runner" r="5" />
      </svg>
      <div ref={card} className="tour-card" role="dialog" aria-modal="false" aria-labelledby="tour-title">
        <div className="tour-progress" aria-hidden="true"><i style={{ width: `${(index / (STEPS.length - 1)) * 100}%` }} /></div>
        <div key={index} className="tour-content" aria-live="polite">
          {index === 0 && <div className="tour-brand"><Logo /><strong>Albert Heijn Analytics Study</strong></div>}
          <div className="tour-where">
            <span className="tour-count">{step.chapter}{index > 0 && !last ? ` · ${index} of ${STEPS.length - 2}` : ""}</span>
            <select aria-label="Jump to a chapter" value={step.chapter}
              onChange={(e) => go(STEPS.findIndex((s) => s.chapter === e.target.value))}>
              {CHAPTERS.map((c) => <option key={c}>{c}</option>)}
            </select>
          </div>
          <h2 id="tour-title">{step.title}</h2>
          <p>{step.body}</p>
          {step.read && <p className="tour-read"><b>{index === 0 || last ? "Tip" : "How to read it"}:</b> {step.read}</p>}
          {step.action && (
            <p className={done ? "tour-task done" : "tour-task"}>
              <span aria-hidden="true">{done ? "✓" : "👆"}</span>
              <strong>{done ? step.action.done : step.action.ask}</strong>
            </p>
          )}
          {step.statistics && <p className="tour-stats">Statistics at work: {step.statistics}</p>}
        </div>
        <div className="tour-actions">
          <button className="quiet" onClick={onClose}>{index === 0 ? "Explore on my own" : "End tour"}</button>
          <span />
          {index > 0 && <button onClick={() => go(index - 1)}>Back</button>}
          <button ref={forward} className={waiting ? "" : done ? "primary ready" : "primary"} onClick={() => (last ? onClose() : go(index + 1))}>
            {index === 0 ? "Start the tour" : last ? "Finish" : waiting ? "Skip" : "Next"}
          </button>
        </div>
      </div>
    </div>
  );
}
