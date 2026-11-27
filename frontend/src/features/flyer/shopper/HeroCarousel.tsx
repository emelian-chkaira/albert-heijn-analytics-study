// The big rotating banner at the top of the flyer. Pauses while the pointer or the keyboard is on it.

import { useEffect, useState } from "react";

import { ProductImage } from "../../catalog";

export interface Slide { title: string; text: string; badge: string; art: string; photo?: string; action: string; onAction: () => void }

export function HeroCarousel({ slides }: { slides: Slide[] }) {
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const current = index % slides.length;
  const move = (step: number) => setIndex((current + step + slides.length) % slides.length);

  useEffect(() => {
    if (paused || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = window.setTimeout(() => setIndex(current + 1), 6000);
    return () => window.clearTimeout(timer);
  }, [current, paused]);

  return (
    <div
      className="hero"
      aria-roledescription="carousel"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <div className="hero-track" style={{ transform: `translateX(-${current * 100}%)` }}>
        {slides.map((slide, i) => (
          // "inert" keeps the hidden slides' buttons out of the tab order.
          <div key={slide.title} className={`hero-slide tone-${i % 3}`} {...(i === current ? {} : { inert: "" })}>
            <div>
              <h3>{slide.title}</h3>
              <p>{slide.text}</p>
              <button onClick={slide.onAction}>{slide.action}</button>
            </div>
            <span className="hero-art" aria-hidden="true"><ProductImage barcode={slide.photo ?? ""} fallback={slide.art} /></span>
            <span className="hero-badge">{slide.badge}</span>
          </div>
        ))}
      </div>
      <button className="hero-arrow prev" onClick={() => move(-1)} aria-label="Previous banner">‹</button>
      <button className="hero-arrow next" onClick={() => move(1)} aria-label="Next banner">›</button>
      <div className="hero-dots">
        {slides.map((slide, i) => (
          <button key={slide.title} className={i === current ? "on" : ""} onClick={() => setIndex(i)} aria-label={`Banner ${i + 1}`} />
        ))}
      </div>
    </div>
  );
}
