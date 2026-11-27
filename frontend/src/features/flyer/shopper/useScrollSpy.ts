// Which department section is on screen, so the side menu can highlight it.

import { useEffect, useState } from "react";

export function useScrollSpy(ids: string[]): string | undefined {
  const [active, setActive] = useState<string>();
  const key = ids.join("|");

  useEffect(() => {
    const onScroll = () => {
      const passed = key.split("|").filter((id) => {
        const top = document.getElementById(id)?.getBoundingClientRect().top;
        return top !== undefined && top < window.innerHeight * 0.35;
      });
      setActive(passed.at(-1) ?? key.split("|")[0]);
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [key]);

  return active;
}
