// A modal window or side drawer: closes on Escape or a click outside, and takes the focus.

import { type ReactNode, useEffect, useRef } from "react";

export function Overlay({ label, side = false, wide = false, onClose, children }: {
  label: string; side?: boolean; wide?: boolean; onClose: () => void; children: ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (dialog && !dialog.open) dialog.showModal();
  }, []);

  return (
    <dialog
      ref={ref}
      className={side ? "overlay drawer" : wide ? "overlay wide" : "overlay"}
      aria-label={label}
      onClose={onClose}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="overlay-body">
        <button className="close" onClick={onClose} aria-label="Close">×</button>
        {children}
      </div>
    </dialog>
  );
}
