// The structure of the whole app: six steps from a question to a decision.
// The sidebar, the step bar and the home page are all built from this one list.

import type { IconName } from "../../shared/ui/Icon";

export interface Page { to: string; label: string; icon: IconName; about: string }
export interface Group { id: string; name: string; pages: Page[] }
export interface Stage extends Group { number: number; asks: string; work: string }

export const START: Group = {
  id: "start", name: "Start",
  pages: [
    { to: "/learn", icon: "home", label: "The journey", about: "How the app fits together." },
    { to: "/workbench", icon: "upload", label: "Analyse your CSV", about: "Your own data, explained, without leaving the browser." },
  ],
};

export const STAGES: Stage[] = [
  {
    id: "question", number: 1, name: "Question",
    asks: "What do we actually need to know?",
    work: "Turn a business worry into a question that data can answer, and pick the method before looking at results.",
    pages: [{ to: "/statistics", icon: "book", label: "Pick a method", about: "Fourteen business questions and the method each one needs." }],
  },
  {
    id: "data", number: 2, name: "Data",
    asks: "What do we have, and can we trust it?",
    work: "Know where every column comes from, what is real, what is simulated and what is missing.",
    pages: [
      { to: "/data", icon: "database", label: "Dataset", about: "Every table, labelled real, derived or simulated." },
      { to: "/explore", icon: "table", label: "Query with SQL", about: "Read-only SQL on the analysis tables." },
    ],
  },
  {
    id: "explore", number: 3, name: "Explore",
    asks: "What is going on?",
    work: "Describe the business before explaining it: levels, spread, trends and groups.",
    pages: [
      { to: "/", icon: "board", label: "Business overview", about: "Sales, forecast and alerts on one screen." },
      { to: "/performance", icon: "quarter", label: "Quarterly performance", about: "Growth quarter on quarter and year on year." },
      { to: "/kpis", icon: "target", label: "KPIs and targets", about: "Measures against targets." },
      { to: "/branches", icon: "store", label: "Branches", about: "Each store against the network." },
      { to: "/segments", icon: "people", label: "Customer segments", about: "Groups found from shopping behaviour." },
      { to: "/customers", icon: "person", label: "Customers and offers", about: "One shopper at a time." },
      { to: "/dashboard", icon: "check", label: "My dashboard", about: "Analyses you pinned." },
    ],
  },
  {
    id: "test", number: 4, name: "Test",
    asks: "Is it real, or just chance?",
    work: "Size a study before running it, quantify uncertainty, and see the traps for yourself.",
    pages: [
      { to: "/experiments", icon: "split", label: "A/B experiments", about: "Plan and simulate a shop experiment." },
      { to: "/concepts", icon: "dice", label: "Concept simulators", about: "Intervals, sampling, paradoxes: move the sliders." },
    ],
  },
  {
    id: "model", number: 5, name: "Model",
    asks: "What happens next, and what drives it?",
    work: "Fit a model, then prove it beats something simple on data it has not seen.",
    pages: [
      { to: "/forecast", icon: "wave", label: "Demand forecast", about: "Units per store and product, with a range." },
      { to: "/quality", icon: "check", label: "Model quality", about: "Errors against simple baselines." },
      { to: "/outlook", icon: "outlook", label: "Business outlook", about: "Eight forecasting methods compete." },
      { to: "/lab", icon: "flask", label: "Analytics lab", about: "Eighteen ready-made analyses." },
    ],
  },
  {
    id: "decide", number: 6, name: "Decide",
    asks: "So what should we do?",
    work: "Turn the evidence into an action, say how sure you are, and what would change your mind.",
    pages: [
      { to: "/cases", icon: "report", label: "Case studies", about: "Five decisions, each with a printable report." },
      { to: "/planner", icon: "calendar", label: "Flyer planner", about: "Draft next flyers from forecast and stock." },
      { to: "/flyer", icon: "tag", label: "Weekly flyer", about: "The result, as a shopper sees it." },
    ],
  },
];

export const TOOLS: Group = {
  id: "tools", name: "Help and tools",
  pages: [
    { to: "/glossary", icon: "book", label: "Glossary", about: "Every term in plain words." },
    { to: "/analyst", icon: "chat", label: "Ask the data", about: "Questions in everyday language." },
    { to: "/assistant", icon: "search", label: "Document search", about: "Search how the project works." },
  ],
};

export const GROUPS: Group[] = [START, ...STAGES, TOOLS];

/** "/branches/3" belongs to the "/branches" page. */
export const section = (pathname: string) => `/${pathname.split("/")[1] ?? ""}`;
export const groupOf = (pathname: string) => GROUPS.find((g) => g.pages.some((p) => p.to === section(pathname)));
export const stageOf = (pathname: string) => STAGES.find((s) => s.pages.some((p) => p.to === section(pathname)));
