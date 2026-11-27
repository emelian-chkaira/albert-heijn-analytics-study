// Light / dark / follow-the-system. The choice is remembered in the browser; "auto" means no
// choice was made, so the operating system's setting (prefers-color-scheme) decides in CSS.

export type Theme = "light" | "dark" | "auto";
const KEY = "gi-theme";

export function getTheme(): Theme {
  try {
    const saved = localStorage.getItem(KEY);
    return saved === "light" || saved === "dark" ? saved : "auto";
  } catch {
    return "auto";   // storage can be blocked (private window): just follow the system
  }
}

export function setTheme(theme: Theme): void {
  const root = document.documentElement;
  if (theme === "auto") root.removeAttribute("data-theme");
  else root.setAttribute("data-theme", theme);
  try {
    if (theme === "auto") localStorage.removeItem(KEY);
    else localStorage.setItem(KEY, theme);
  } catch {
    /* not remembered, still applied for this visit */
  }
}
