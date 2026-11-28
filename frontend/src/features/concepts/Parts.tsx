// Pieces every simulator uses.

import type { ReactNode } from "react";

export function Slider({ label, value, min, max, step = 1, onChange, show }: {
  label: ReactNode; value: number; min: number; max: number; step?: number; onChange: (v: number) => void; show?: string;
}) {
  return (
    <label className="field grow slider">
      <span>{label}: <b>{show ?? value}</b></span>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  );
}

export function Lesson({ see, matters, tryThis }: { see: ReactNode; matters: string; tryThis: string }) {
  return (
    <div className="lesson">
      <div><h3>What you see</h3><p>{see}</p></div>
      <div><h3>Try this</h3><p>{tryThis}</p></div>
      <div><h3>In a supermarket</h3><p>{matters}</p></div>
    </div>
  );
}
