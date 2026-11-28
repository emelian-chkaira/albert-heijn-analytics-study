// The two ways into the same pages: "Analytics" to use the work, "Learn" to study it.
// Only the menu and the amount of explanation differ; no page exists twice.

import { GROUPS, type Group } from "../features/journey";

export type Mode = "analytics" | "learn";

export const MODES: { key: Mode; label: string; about: string; home: string }[] = [
  { key: "analytics", label: "Analytics", about: "Plan flyers and read the business", home: "/" },
  { key: "learn", label: "Learn", about: "Study statistics step by step", home: "/learn" },
];

const ANALYTICS: Group[] = [
  {
    id: "flyer", name: "Flyer planning",
    pages: [
      { to: "/", icon: "home", label: "Home", about: "Next week's flyer and the business at a glance." },
      { to: "/planner", icon: "calendar", label: "Flyer planner", about: "Build the coming flyers." },
      { to: "/flyer", icon: "tag", label: "Weekly flyer", about: "What shoppers see." },
    ],
  },
  {
    id: "business", name: "Business",
    pages: [
      { to: "/performance", icon: "quarter", label: "Quarterly performance", about: "" },
      { to: "/outlook", icon: "outlook", label: "Business outlook", about: "" },
      { to: "/kpis", icon: "target", label: "KPIs and targets", about: "" },
      { to: "/dashboard", icon: "board", label: "My dashboard", about: "" },
    ],
  },
  {
    id: "operations", name: "Operations",
    pages: [
      { to: "/forecast", icon: "wave", label: "Demand forecast", about: "" },
      { to: "/branches", icon: "store", label: "Branches", about: "" },
      { to: "/segments", icon: "people", label: "Customer segments", about: "" },
      { to: "/customers", icon: "person", label: "Customers and offers", about: "" },
    ],
  },
  {
    id: "analyse", name: "Analyse",
    pages: [
      { to: "/lab", icon: "flask", label: "Analytics lab", about: "" },
      { to: "/experiments", icon: "split", label: "A/B experiments", about: "" },
      { to: "/analyst", icon: "chat", label: "Ask the data", about: "" },
      { to: "/explore", icon: "table", label: "Data and SQL", about: "" },
    ],
  },
  {
    id: "project", name: "Project",
    pages: [
      { to: "/quality", icon: "check", label: "Model quality", about: "" },
      { to: "/data", icon: "database", label: "Dataset", about: "" },
      { to: "/assistant", icon: "search", label: "Document search", about: "" },
      { to: "/glossary", icon: "book", label: "Glossary", about: "" },
    ],
  },
];

export const menuOf = (mode: Mode): Group[] => (mode === "learn" ? GROUPS : ANALYTICS);

/** Pages only the Learn menu lists. Opening one switches to Learn; shared pages keep the tab. */
const listed = new Set(ANALYTICS.flatMap((g) => g.pages.map((p) => p.to)));
const LEARN_ONLY = new Set(GROUPS.flatMap((g) => g.pages.map((p) => p.to)).filter((to) => !listed.has(to)));

export const modeFor = (section: string, chosen: Mode): Mode => (LEARN_ONLY.has(section) ? "learn" : chosen);
