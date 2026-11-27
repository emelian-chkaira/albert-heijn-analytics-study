// State that survives a reload, kept in this browser only. Storage can be blocked, so every
// access is guarded and the state then simply lasts as long as the page.

import { useCallback, useState } from "react";

function read<T>(key: string, initial: T): T {
  try {
    const saved = localStorage.getItem(key);
    return saved === null ? initial : (JSON.parse(saved) as T);
  } catch {
    return initial;
  }
}

export function usePersisted<T>(key: string, initial: T): [T, (next: T | ((current: T) => T)) => void] {
  const [value, setValue] = useState<T>(() => read(key, initial));
  const update = useCallback(
    (next: T | ((current: T) => T)) =>
      setValue((current) => {
        const result = typeof next === "function" ? (next as (c: T) => T)(current) : next;
        try {
          localStorage.setItem(key, JSON.stringify(result));
        } catch {
          /* not remembered */
        }
        return result;
      }),
    [key],
  );
  return [value, update];
}
