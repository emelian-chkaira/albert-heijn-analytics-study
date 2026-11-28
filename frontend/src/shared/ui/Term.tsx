// A word with its meaning attached: dotted underline, click or hover to read it.

import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link } from "react-router-dom";

import { findTerm, type GlossaryTerm, termById } from "../lib/glossary";
import "./term.css";

function Bubble({ id, term, anchor, onEnter, onLeave }: {
  id: string; term: GlossaryTerm; anchor: HTMLElement; onEnter: () => void; onLeave: () => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  // Placed from the word's position, then nudged so it stays inside the window.
  useLayoutEffect(() => {
    const element = box.current;
    if (!element) return;
    const a = anchor.getBoundingClientRect();
    const width = element.offsetWidth;
    const height = element.offsetHeight;
    const x = Math.min(Math.max(a.left, 8), document.documentElement.clientWidth - width - 8);
    const below = a.bottom + 8 + height <= window.innerHeight || a.top < height + 8;
    element.style.left = `${x}px`;
    element.style.top = `${below ? a.bottom + 8 : a.top - height - 8}px`;
  });
  return createPortal(
    <div ref={box} id={id} role="tooltip" className="term-bubble" onMouseEnter={onEnter} onMouseLeave={onLeave}>
      <strong>{term.name}</strong>
      <p>{term.meaning}</p>
      <p><b>How to read it:</b> {term.read}</p>
      {term.trap && <p className="term-trap"><b>Watch out:</b> {term.trap}</p>}
      <Link to={`/glossary#${term.id}`}>All terms →</Link>
    </div>,
    document.body,
  );
}

export function Term({ id, children }: { id: string; children?: React.ReactNode }) {
  const term = termById(id);
  const bubbleId = useId();
  const [open, setOpen] = useState(false);
  const word = useRef<HTMLButtonElement>(null);
  const timer = useRef(0);

  const show = () => { window.clearTimeout(timer.current); setOpen(true); };
  const hideSoon = () => { timer.current = window.setTimeout(() => setOpen(false), 180); };

  useEffect(() => {
    if (!open) return;
    const away = (event: Event) => {
      if (event.target instanceof Element && event.target.closest(".term-bubble, .term") === null) setOpen(false);
    };
    const key = (event: KeyboardEvent) => { if (event.key === "Escape") setOpen(false); };
    const scrolled = () => setOpen(false);
    document.addEventListener("pointerdown", away);
    document.addEventListener("keydown", key);
    window.addEventListener("scroll", scrolled, { passive: true });
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("keydown", key);
      window.removeEventListener("scroll", scrolled);
    };
  }, [open]);
  useEffect(() => () => window.clearTimeout(timer.current), []);

  if (!term) return <>{children}</>;
  return (
    <>
      <button
        ref={word} type="button" className="term" aria-describedby={open ? bubbleId : undefined} aria-expanded={open}
        onClick={show} onMouseEnter={show} onMouseLeave={hideSoon} onFocus={show} onBlur={hideSoon}
      >
        {children ?? term.name}
      </button>
      {open && word.current && <Bubble id={bubbleId} term={term} anchor={word.current} onEnter={show} onLeave={hideSoon} />}
    </>
  );
}

/** Plain text, with the first term it contains turned into a hint. */
export function WithTerms({ text }: { text: string }) {
  const found = findTerm(text);
  if (!found) return <>{text}</>;
  return (
    <>
      {text.slice(0, found.start)}
      <Term id={found.term.id}>{text.slice(found.start, found.end)}</Term>
      {text.slice(found.end)}
    </>
  );
}
