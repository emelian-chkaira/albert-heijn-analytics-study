// What is being dragged: an offer from this week's flyer or a product from the shelf.
// Dragging needs a mouse, so every move also has a button or a menu.

import type { DragEvent } from "react";

export interface Dragged { product: number; discount: number; from: "flyer" | "shelf"; week: string }

const TYPE = "application/x-offer";

export const startDrag = (event: DragEvent, item: Dragged) => {
  event.dataTransfer.setData(TYPE, JSON.stringify(item));
  event.dataTransfer.effectAllowed = "move";
};

/** Props that turn an element into a drop target for offers. */
export function dropZone(accepts: boolean, onDrop: (item: Dragged) => void) {
  return {
    onDragOver: (event: DragEvent<HTMLElement>) => {
      if (!accepts || !event.dataTransfer.types.includes(TYPE)) return;
      event.preventDefault();
      event.currentTarget.classList.add("over");
    },
    onDragLeave: (event: DragEvent<HTMLElement>) => {
      if (!event.currentTarget.contains(event.relatedTarget as Node | null)) event.currentTarget.classList.remove("over");
    },
    onDrop: (event: DragEvent<HTMLElement>) => {
      event.currentTarget.classList.remove("over");
      const data = event.dataTransfer.getData(TYPE);
      if (!data) return;
      event.preventDefault();
      onDrop(JSON.parse(data) as Dragged);
    },
  };
}
