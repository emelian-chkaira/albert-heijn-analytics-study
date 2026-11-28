// Pure geometry for the tour: where the card goes and how the arrow reaches the target.

export interface Rect { x: number; y: number; w: number; h: number }
export interface Point { x: number; y: number }
export interface Arrow { from: Point; bend: Point; to: Point }

const EDGE = 12;
const clamp = (v: number, low: number, high: number) => Math.min(Math.max(v, low), Math.max(low, high));
export const centre = (r: Rect): Point => ({ x: r.x + r.w / 2, y: r.y + r.h / 2 });

/** Move ``from`` a share of the way to ``to``; this is what makes things glide. */
export function ease(from: Rect | undefined, to: Rect, share: number): Rect {
  if (!from) return to;
  const step = (a: number, b: number) => (Math.abs(b - a) < 0.5 ? b : a + (b - a) * share);
  return { x: step(from.x, to.x), y: step(from.y, to.y), w: step(from.w, to.w), h: step(from.h, to.h) };
}

/** A spot for the card that leaves room for an arrow: beside, below or above the target. */
export function placeCard(target: Rect | undefined, w: number, h: number, vw: number, vh: number): Rect {
  if (!target) return { x: (vw - w) / 2, y: (vh - h) / 2, w, h };
  if (vw <= 700) {
    const low = centre(target).y < vh / 2;   // keep the card in the other half of a phone screen
    return { x: EDGE, y: low ? vh - h - EDGE : EDGE, w, h };
  }
  const middle = centre(target);
  for (const gap of [96, 56, 28]) {
    if (target.x + target.w + gap + w < vw - EDGE) return { x: target.x + target.w + gap, y: clamp(middle.y - h / 2, EDGE, vh - h - EDGE), w, h };
    if (target.y + target.h + gap + h < vh - EDGE) return { x: clamp(middle.x - w / 2 + gap, EDGE, vw - w - EDGE), y: target.y + target.h + gap, w, h };
    if (target.x - gap - w > EDGE) return { x: target.x - gap - w, y: clamp(middle.y - h / 2, EDGE, vh - h - EDGE), w, h };
    if (target.y - gap - h > EDGE) return { x: clamp(middle.x - w / 2 + gap, EDGE, vw - w - EDGE), y: target.y - gap - h, w, h };
  }
  return { x: vw - w - EDGE, y: vh - h - EDGE, w, h };
}

/** The point where the line from the middle of ``r`` towards ``towards`` leaves ``r``. */
function edge(r: Rect, towards: Point, spare: number): Point {
  const c = centre(r);
  const dx = towards.x - c.x;
  const dy = towards.y - c.y;
  const scale = Math.min((r.w / 2 + spare) / Math.abs(dx || 1e-6), (r.h / 2 + spare) / Math.abs(dy || 1e-6));
  return { x: c.x + dx * scale, y: c.y + dy * scale };
}

/** A curved arrow from the card to the target; none when they are too close to need one. */
export function arrowBetween(card: Rect, target: Rect): Arrow | undefined {
  // Aim at the part of a wide or tall target that is nearest to the card.
  const near = {
    x: clamp(centre(card).x, target.x + Math.min(40, target.w / 2), target.x + target.w - Math.min(40, target.w / 2)),
    y: clamp(centre(card).y, target.y + Math.min(24, target.h / 2), target.y + target.h - Math.min(24, target.h / 2)),
  };
  const from = edge(card, near, 4);
  const to = edge(target, from, 10);
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  const length = Math.hypot(dx, dy);
  const overlaps = card.x < target.x + target.w && target.x < card.x + card.w
    && card.y < target.y + target.h && target.y < card.y + card.h;
  if (overlaps || length < 18) return undefined;
  const curve = Math.min(70, length * 0.35);
  const bend = { x: (from.x + to.x) / 2 - (dy / length) * curve, y: (from.y + to.y) / 2 + (dx / length) * curve };
  return { from, bend, to };
}

export function along({ from, bend, to }: Arrow, t: number): Point {
  const u = 1 - t;
  return { x: u * u * from.x + 2 * u * t * bend.x + t * t * to.x, y: u * u * from.y + 2 * u * t * bend.y + t * t * to.y };
}
