// Describing a list of numbers, and making repeatable random ones.

export const sum = (values: number[]) => values.reduce((total, v) => total + v, 0);
export const mean = (values: number[]) => sum(values) / values.length;

/** Sample variance (divides by n - 1). */
export function variance(values: number[]): number {
  if (values.length < 2) return NaN;
  const m = mean(values);
  return values.reduce((total, v) => total + (v - m) ** 2, 0) / (values.length - 1);
}
export const sd = (values: number[]) => Math.sqrt(variance(values));

/** Quantile of already sorted values, interpolating between neighbours (as NumPy does). */
export function quantileSorted(sorted: number[], q: number): number {
  const at = (sorted.length - 1) * q;
  const low = Math.floor(at);
  const high = Math.ceil(at);
  return sorted[low] + (sorted[high] - sorted[low]) * (at - low);
}
export const sortNumbers = (values: number[]) => [...values].sort((a, b) => a - b);
export const median = (values: number[]) => quantileSorted(sortNumbers(values), 0.5);

/** Adjusted Fisher-Pearson skewness. */
export function skewness(values: number[]): number {
  const n = values.length;
  const m = mean(values);
  let m2 = 0;
  let m3 = 0;
  for (const v of values) {
    m2 += (v - m) ** 2;
    m3 += (v - m) ** 3;
  }
  m2 /= n;
  m3 /= n;
  if (n < 3 || m2 === 0) return 0;
  return (Math.sqrt(n * (n - 1)) / (n - 2)) * (m3 / m2 ** 1.5);
}

export interface Summary {
  n: number; mean: number; median: number; sd: number; min: number; max: number;
  q1: number; q3: number; skew: number; outliers: number; fences: [number, number];
}

export function summarise(values: number[]): Summary {
  const sorted = sortNumbers(values);
  const q1 = quantileSorted(sorted, 0.25);
  const q3 = quantileSorted(sorted, 0.75);
  const reach = 1.5 * (q3 - q1);
  const fences: [number, number] = [q1 - reach, q3 + reach];
  return {
    n: values.length, mean: mean(values), median: quantileSorted(sorted, 0.5), sd: sd(values),
    min: sorted[0], max: sorted[sorted.length - 1], q1, q3, skew: skewness(values),
    outliers: sorted.filter((v) => v < fences[0] || v > fences[1]).length, fences,
  };
}

export interface Bin { from: number; to: number; count: number }

export function histogram(values: number[], bins?: number, range?: [number, number]): Bin[] {
  if (!values.length) return [];
  let low = range?.[0] ?? values.reduce((a, b) => Math.min(a, b), Infinity);
  let high = range?.[1] ?? values.reduce((a, b) => Math.max(a, b), -Infinity);
  if (low === high) { low -= 0.5; high += 0.5; }
  const count = bins ?? Math.min(Math.max(Math.ceil(Math.log2(values.length) + 1), 5), 30);
  const width = (high - low) / count;
  const result = Array.from({ length: count }, (_, i) => ({ from: low + i * width, to: low + (i + 1) * width, count: 0 }));
  for (const v of values) {
    if (v < low || v > high) continue;
    result[Math.min(Math.floor((v - low) / width), count - 1)].count++;
  }
  return result;
}

/** A small seeded random generator, so a simulation can be repeated exactly. */
export function random(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A normally distributed number (Box-Muller). */
export function gaussian(next: () => number, centre = 0, spread = 1): number {
  const radius = Math.sqrt(-2 * Math.log(1 - next()));
  return centre + spread * radius * Math.cos(2 * Math.PI * next());
}
