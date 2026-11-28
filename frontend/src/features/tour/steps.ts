// The stops of the tour: where to go, what the arrow points at, and what the visitor can try there.

export interface Action {
  on: "click" | "input" | "change";
  ask: string;
  done: string;
  /** Go to the next stop as soon as it is done. */
  auto?: boolean;
}

export interface Step {
  chapter: string; title: string;
  /** What you are looking at and why it is there. */
  body: string;
  /** How to read it. */
  read?: string;
  path?: string;
  /** CSS selector of what the arrow points at; ``fallback`` is used until it appears. */
  target?: string;
  fallback?: string;
  action?: Action;
  statistics?: string;
}

export const STEPS: Step[] = [
  {
    chapter: "Welcome", title: "Plan flyers, or learn how", path: "/",
    body: "A learning project to learn statistics, forecasting and analytics through real retail use cases. Stores and products are real open data; shoppers and sales are simulated. It is not affiliated with Albert Heijn.",
    read: "Each stop says what you see and how to read it. Use Next and Back, or jump to a chapter. It takes about six minutes.",
  },
  {
    chapter: "Welcome", title: "Two tabs", path: "/",
    target: ".mode-switch",
    body: "Analytics is for doing the work: flyer planning, the business and the models. Learn walks through the same project step by step.",
    read: "Both show the same pages and numbers. Only the menu and the amount of explanation differ.",
  },
  {
    chapter: "Flyer planning", title: "Next week's flyer", path: "/",
    target: ".next-flyer",
    body: "The offers shoppers would see next week, and the way into the planner.",
    action: { on: "click", ask: "Open the flyer planner", done: "Opening it…", auto: true },
  },
  {
    chapter: "Flyer planning", title: "Choose what the flyer is for", path: "/planner",
    target: ".strategy-cards",
    body: "Four goals. Each sets what matters and how much margin may be given away.",
    read: "There is no best one: “Compare all four” shows what each trades for what.",
    action: { on: "click", ask: "Pick another goal", done: "The draft is being redone." },
    statistics: "Weighted scoring under a budget",
  },
  {
    chapter: "Flyer planning", title: "Watch what a change does", path: "/planner",
    target: ".effect-bar", fallback: ".strategy-cards",
    body: "Offers, extra revenue, net margin and budget for the week on screen. It stays in view while you work.",
    read: "Extra revenue is what the offers add on top of normal sales. Net margin below zero is money given up to get it. Undo takes the last change back.",
  },
  {
    chapter: "Flyer planning", title: "Add a product yourself", path: "/planner",
    target: ".shelf", fallback: ".effect-bar",
    body: "Products that did not make it, with the reason. Press + or drag one into the flyer.",
    read: "It takes the place of the weakest suggestion. Dragging an offer onto another week moves it there.",
    action: { on: "click", ask: "Press + on any product", done: "Added. See the bar above the flyer." },
  },
  {
    chapter: "Flyer planning", title: "Is it ready?", path: "/planner",
    target: ".checks-list", fallback: ".effect-bar",
    body: "Budget, the Dutch price rule, order dates and stock, checked as you arrange.",
    read: "An orange mark is not an error. It is something to decide on knowingly.",
  },
  {
    chapter: "Flyer planning", title: "History and the year ahead", path: "/planner",
    target: "main .planner-tabs",
    body: "Two more views: what past promotions really did, and the Dutch retail calendar.",
    read: "Watch margin as well as revenue when you read past promotions.",
    action: { on: "click", ask: "Open another view", done: "That is the other view." },
  },
  {
    chapter: "Flyer planning", title: "What the shopper sees", path: "/flyer",
    target: "main .shop-bar",
    body: "The decisions become a flyer. This is a mock-up: nothing can be bought.",
    read: "Switch to the planner view at the top to see why each product was picked.",
  },
  {
    chapter: "Learn", title: "The map: six steps", path: "/learn",
    target: ".sidebar nav",
    body: "In Learn, the menu follows the order of a real analysis: question, data, explore, test, model, decide.",
    read: "Open a numbered step to see its pages.",
  },
  {
    chapter: "1 · Question", title: "Start with the question", path: "/learn",
    target: ".steps a[href=\"/statistics\"]",
    body: "An analysis starts with a decision somebody has to make, not with a chart.",
    action: { on: "click", ask: "Click “Pick a method”", done: "Opening it…", auto: true },
  },
  {
    chapter: "1 · Question", title: "Question, method, trap", path: "/statistics",
    target: "main .topic-chips",
    body: "Fourteen retail questions. Each card says who asks it, which method answers it and what can fool you.",
    read: "Choose the method before you look at results.",
    action: { on: "click", ask: "Pick a topic", done: "The cards are filtered." },
  },
  {
    chapter: "2 · Data", title: "Know what you are looking at", path: "/data",
    target: "main .data-tables",
    body: "Every table behind the app. Open one to see its rows and what the columns mean.",
    read: "Real means from open data, derived means calculated from it, simulated means invented by the project. A result can only be as true as its data.",
    statistics: "Data quality and where data comes from",
  },
  {
    chapter: "3 · Explore", title: "Where is the business now?", path: "/",
    target: "main .kpi-grid",
    body: "Sales, the forecast, stock alerts and customers on one screen.",
    read: "Never read a number alone: each one has a comparison underneath, such as the previous four weeks or a simple forecast.",
    statistics: "Descriptive statistics",
  },
  {
    chapter: "3 · Explore", title: "Help on every page", path: "/",
    target: "main .guide",
    body: "A panel says what the page answers, how to read it and what can fool you. Dotted words explain themselves anywhere.",
    read: "The numbered bar above it shows which of the six steps you are in.",
    action: { on: "click", ask: "Click a dotted word (or the ? bar)", done: "Every term and page works like this." },
  },
  {
    chapter: "3 · Explore", title: "Who shops here?", path: "/segments",
    target: "main .segment-grid > :first-child",
    body: "Shoppers grouped by how they behave: what they buy, how often and how they react to offers. The groups were found by the computer.",
    read: "Read each card by what sets the group apart. Groups overlap, so treat them as tendencies, not boxes.",
    statistics: "k-means clustering",
  },
  {
    chapter: "4 · Test", title: "How many shoppers do we need?", path: "/experiments",
    target: "[data-tour=\"effect\"]",
    body: "Before testing an offer, decide the smallest effect worth finding.",
    read: "A smaller effect needs far more shoppers. Watch the numbers under the controls.",
    action: { on: "input", ask: "Drag this slider", done: "See how the sample size moved." },
    statistics: "Sample size and statistical power",
  },
  {
    chapter: "4 · Test", title: "Set a trap", path: "/experiments",
    target: "[data-tour=\"peek\"]",
    body: "Suppose the offer does nothing at all, but we check the result ten times and stop when it looks good.",
    action: { on: "click", ask: "Click this choice", done: "Set.", auto: true },
    statistics: "Peeking",
  },
  {
    chapter: "4 · Test", title: "Let chance play", path: "/experiments",
    target: "[data-tour=\"run\"]",
    body: "2,000 made-up experiments, each with an offer that has no effect.",
    action: { on: "click", ask: "Run them", done: "Running…", auto: true },
    statistics: "Simulation",
  },
  {
    chapter: "4 · Test", title: "Effects out of nothing", path: "/experiments",
    target: "[data-tour=\"result\"]", fallback: "[data-tour=\"run\"]",
    body: "The offer did nothing, yet some experiments still “find” an effect.",
    read: "Compare checking once with stopping at any good-looking check. Peeking finds far more false winners.",
    statistics: "Hypothesis testing, false alarms",
  },
  {
    chapter: "4 · Test", title: "See why traps happen", path: "/concepts",
    target: "main .tabs",
    body: "Six simulators: sampling, confidence intervals, multiple testing, regression to the mean, Simpson's paradox, mean against median.",
    read: "Move one slider at a time. Each ends with what it means in a supermarket.",
    action: { on: "click", ask: "Open another idea", done: "Try its sliders after the tour." },
  },
  {
    chapter: "5 · Model", title: "What will sell?", path: "/forecast",
    target: "main .filters",
    body: "Units per week with the next four weeks predicted, for any store, category or product.",
    read: "The range matters as much as the line: order for what could happen, not only the middle.",
    action: { on: "change", ask: "Choose a store", done: "The chart now shows that store." },
    statistics: "Gradient boosting with quantile ranges",
  },
  {
    chapter: "5 · Model", title: "Can the model be trusted?", path: "/quality",
    target: "main .kpi-grid",
    body: "The models are scored on weeks and shoppers they did not learn from.",
    read: "WAPE is the size of the misses as a share of sales: lower is better. It only counts if it beats the simple method beside it.",
    statistics: "Backtesting against a baseline",
  },
  {
    chapter: "5 · Model", title: "Run an analysis yourself", path: "/lab",
    target: "main .data-main button.primary",
    body: "Eighteen ready-made analyses with inputs already filled in. This one asks how sensitive shoppers are to price.",
    action: { on: "click", ask: "Run the analysis", done: "Calculating…", auto: true },
    statistics: "Log-log regression",
  },
  {
    chapter: "5 · Model", title: "Read the result", path: "/lab",
    target: "[data-tour=\"lab-result\"] > :first-child", fallback: "main .data-main button.primary",
    body: "Findings come first in plain words, then charts and tables.",
    read: "Then ask what could mislead: were prices cut when demand was already high? (Nothing yet? Wait a moment or press Run.)",
    statistics: "Price elasticity",
  },
  {
    chapter: "6 · Decide", title: "A recommendation with its limits", path: "/cases/promotions",
    target: "main .answer-box",
    body: "Five worked case studies. This one asks whether promotions earn money.",
    read: "Answer first, then how sure it is. Below: the evidence, what it cannot tell you, and next steps. It prints as a report.",
    statistics: "Uplift against a baseline, margin",
  },
  {
    chapter: "Your turn", title: "Bring your own table", path: "/workbench",
    target: "main .dropzone",
    body: "Load your own CSV, or practice data with effects planted in it. The file stays in your browser.",
    action: { on: "click", ask: "Use the practice data", done: "Loaded.", auto: true },
  },
  {
    chapter: "Your turn", title: "Let it find what is real", path: "/workbench",
    target: "main .workbench .tabs", fallback: "main .dropzone",
    body: "Six tabs: check the data, automatic findings, compare two columns, over time, predict a number, report.",
    read: "“Start here” tests every pair and keeps only what survives a stricter bar, because testing many things finds some by luck.",
    action: { on: "click", ask: "Open “2. Start here”", done: "Add any result to your report." },
    statistics: "Multiple testing correction",
  },
  {
    chapter: "Help and finish", title: "Every term in one place", path: "/glossary",
    target: "main label.field",
    body: "Plain meanings, how to read each value and the usual mistake.",
    read: "Search here whenever a word is unfamiliar.",
  },
  {
    chapter: "Help and finish", title: "That's the idea",
    body: "Question first, then the data, then a test or a model, then a decision that says how sure it is.",
    read: "A good next move: read a case study and say in your own words why that method was chosen.",
  },
];
