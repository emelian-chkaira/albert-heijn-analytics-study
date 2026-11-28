// The stops of the tour: where to go, what the arrow points at, and what the visitor can try there.

export interface Action {
  on: "click" | "input" | "change";
  ask: string;
  done: string;
  /** Go to the next stop as soon as it is done. */
  auto?: boolean;
}

export interface Step {
  chapter: string; title: string; body: string;
  path?: string;
  /** CSS selector of what the arrow points at; ``fallback`` is used until it appears. */
  target?: string;
  fallback?: string;
  action?: Action;
  statistics?: string;
}

export const STEPS: Step[] = [
  {
    chapter: "Welcome", title: "Learn statistics by trying it",
    body: "This is a learning project that shows real-world uses of statistics in a supermarket business. "
      + "Follow the arrow and try things yourself; it takes about two minutes. Stores and products are open data, "
      + "shoppers and sales are simulated, and it is not affiliated with Albert Heijn.",
  },
  {
    chapter: "The map", title: "Start with the questions", target: '.sidebar nav a[href="/statistics"]',
    body: "Every page here answers a business question.",
    action: { on: "click", ask: "Click “Statistics in practice”", done: "Opening it…", auto: true },
  },
  {
    chapter: "The map", title: "Question, method, trap", path: "/statistics", target: "main .topic-chips",
    body: "Each card names the method and what can fool you.",
    action: { on: "click", ask: "Pick a topic", done: "The cards are filtered." },
  },
  {
    chapter: "Experiments", title: "How many shoppers do we need?", path: "/experiments", target: '[data-tour="effect"]',
    body: "A small effect is hard to see, so it needs far more shoppers. Watch the numbers underneath.",
    action: { on: "input", ask: "Drag this slider", done: "See how the sample size moved." },
    statistics: "Sample size and power",
  },
  {
    chapter: "Experiments", title: "Set a trap", path: "/experiments", target: '[data-tour="peek"]',
    body: "Suppose the offer does nothing at all, but we check the result ten times.",
    action: { on: "click", ask: "Click this choice", done: "Set.", auto: true },
    statistics: "Peeking",
  },
  {
    chapter: "Experiments", title: "Let chance play", path: "/experiments", target: '[data-tour="run"]',
    body: "2,000 made-up experiments, each with an offer that has no effect.",
    action: { on: "click", ask: "Run them", done: "Running…", auto: true },
    statistics: "Simulation, false alarms",
  },
  {
    chapter: "Experiments", title: "Effects out of nothing", path: "/experiments",
    target: '[data-tour="result"]', fallback: '[data-tour="run"]',
    body: "Compare checking once with stopping at any good-looking check. The offer did nothing, yet peeking “finds” far more winners.",
    statistics: "Hypothesis testing",
  },
  {
    chapter: "Forecasting", title: "What will sell?", path: "/forecast", target: "main .filters",
    body: "Each forecast has a low and a high case, and is compared with a simple guess.",
    action: { on: "change", ask: "Choose a store", done: "The chart now shows that store." },
    statistics: "Gradient boosting, quantiles",
  },
  {
    chapter: "Decisions", title: "Did promotions pay off?", path: "/planner", target: "main .planner-tabs",
    body: "Selling more is not the same as earning more. The analytics tab shows the difference.",
    action: { on: "click", ask: "Open another tab", done: "That is the other view." },
    statistics: "Baselines and uplift",
  },
  {
    chapter: "Decisions", title: "What the shopper sees", path: "/flyer", target: "main .shop-bar",
    body: "The model's choices become a flyer. Search it, or build a pretend shopping list.",
    statistics: "Demand at different discounts",
  },
  {
    chapter: "Your turn", title: "Run a real analysis", path: "/lab", target: "main .data-main button.primary",
    body: "How sensitive are shoppers to price? The inputs are already filled in.",
    action: { on: "click", ask: "Run the analysis", done: "Calculating…", auto: true },
    statistics: "Log-log regression",
  },
  {
    chapter: "Your turn", title: "Read the result", path: "/lab",
    target: '[data-tour="lab-result"] > :first-child', fallback: "main .data-main button.primary",
    body: "Findings come first in plain words. Then ask what could mislead: were prices cut when demand was already high? (Nothing yet? Press Run.)",
    statistics: "Price elasticity",
  },
  {
    chapter: "Done", title: "That's the idea",
    body: "Question first, then the method, then what could mislead you. “Statistics in practice” lists 14 cases to explore.",
  },
];
