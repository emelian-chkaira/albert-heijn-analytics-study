// The explanation shown at the top of every page: what it answers, how to read it,
// what can fool you, and where to go next.

export interface Guide {
  answers: string;
  read: string[];
  trap: string;
  terms: string[];   // glossary ids
  next?: { to: string; label: string };
}

export const GUIDES: Record<string, Guide> = {
  "/workbench": {
    answers: "What does my own table say, and how far can I trust it?",
    read: ["Load a file or use the practice data.", "Check the data first, then work through the tabs from left to right.", "Add what matters to the report and print it."],
    trap: "Testing everything and reporting only what looked significant.",
    terms: ["pvalue", "ci", "multiple", "correlation"], next: { to: "/cases", label: "See worked cases" },
  },
  "/statistics": {
    answers: "Which method fits the question I have?",
    read: ["Filter by topic, then find the question closest to yours.", "Each card names who asks it, the method, and the usual mistake.", "Open the linked page to see the method running on the data."],
    trap: "Choosing the method after seeing which one gives the answer you wanted.",
    terms: ["pvalue", "effect", "baseline"], next: { to: "/data", label: "Check the data" },
  },
  "/data": {
    answers: "What data is there, where does it come from and how much of it is real?",
    read: ["Each table is labelled real (open data), derived or simulated.", "Open a table to see its columns and rows."],
    trap: "Shoppers and receipts are simulated: findings show that the method works, not how Albert Heijn customers behave.",
    terms: ["median", "outlier"], next: { to: "/explore", label: "Query it" },
  },
  "/explore": {
    answers: "Can I check something myself that no page shows?",
    read: ["Pick a dataset, start from an example and change it.", "The dataset you picked is also available as the table 'data'.", "Only reading is possible, so you cannot break anything."],
    trap: "Averaging averages. Sum first, then divide.",
    terms: ["mean", "median"], next: { to: "/", label: "See the business" },
  },
  "/": {
    answers: "What sold, what is expected next and where is attention needed?",
    read: ["Each figure has a comparison; read the pair, not the number.", "Green is favourable, red unfavourable, amber needs a look."],
    trap: "One week against the previous one is mostly noise. Compare four-week blocks and the same period last year.",
    terms: ["wape", "baseline", "seasonality"], next: { to: "/performance", label: "Look at quarters" },
  },
  "/performance": {
    answers: "Are we growing, compared with last quarter and with the same quarter last year?",
    read: ["Year on year removes the seasonal pattern; quarter on quarter does not.", "Faded bars are incomplete quarters and get no growth rate."],
    trap: "Reading a December-to-March drop as decline when it happens every year.",
    terms: ["seasonality", "index"], next: { to: "/kpis", label: "Set targets" },
  },
  "/kpis": {
    answers: "Which measures are on target and which are not?",
    read: ["Targets start at last year's monthly average, 3% better.", "Only complete months are used."],
    trap: "A target met by chance one month and missed the next. Watch several months.",
    terms: ["kpi", "sd"], next: { to: "/branches", label: "Compare branches" },
  },
  "/branches": {
    answers: "How does one store differ from the network?",
    read: ["100 means the network average; 120 is 20% above it.", "Start with 'what stands out', then stock and flyer preparation."],
    trap: "Ranking stores without looking at who shops there. A student store is not a worse family store.",
    terms: ["index", "rtm", "cover"], next: { to: "/segments", label: "Understand customers" },
  },
  "/segments": {
    answers: "Which kinds of shoppers are there?",
    read: ["Each card describes a group by what sets it apart.", "On the map, dots close together shop alike.", "In the heat table, 200 means twice the average share."],
    trap: "Clustering always returns groups. Check that they are stable and useful before naming them.",
    terms: ["clustering", "silhouette", "pca"], next: { to: "/customers", label: "Look at one shopper" },
  },
  "/customers": {
    answers: "What does this shopper buy, and what should we offer?",
    read: ["Pick a shopper on the left.", "Every offer states the reason and has passed stock and margin checks."],
    trap: "A recommendation that would have been bought anyway only gives away discount.",
    terms: ["hitrate", "basket", "churn"], next: { to: "/experiments", label: "Test an idea" },
  },
  "/dashboard": {
    answers: "How are the analyses I care about doing today?",
    read: ["Pin results in the analytics lab or the data assistant; they are recalculated each time."],
    trap: "A dashboard full of charts nobody acts on. Keep the ones that change a decision.",
    terms: ["kpi"],
  },
  "/experiments": {
    answers: "How big must a test be, and what can chance alone produce?",
    read: ["Step 1: set the smallest effect worth finding and read the number of shoppers needed.", "Step 2: choose what is really true and let 2,000 experiments try to find it."],
    trap: "Stopping as soon as the result looks significant.",
    terms: ["power", "pvalue", "ci", "peeking"], next: { to: "/concepts", label: "Play with the concepts" },
  },
  "/concepts": {
    answers: "Why do these statistical traps happen?",
    read: ["Choose a simulator, move one slider at a time and watch what changes.", "Each one ends with what it means for a shop."],
    trap: "Believing a single run. Press 'new sample' a few times.",
    terms: ["ci", "multiple", "rtm", "simpson"], next: { to: "/forecast", label: "Model what comes next" },
  },
  "/forecast": {
    answers: "How many units will each store need in the next four weeks?",
    read: ["Solid line: what happened. Dashed or shaded: the forecast and its 80% range.", "The stock table turns the forecast into what to order."],
    trap: "Ordering exactly the central forecast: demand is above it about half the time.",
    terms: ["wape", "coverage", "horizon", "cover"], next: { to: "/quality", label: "Check the model" },
  },
  "/quality": {
    answers: "Should anyone trust these models?",
    read: ["Compare each model with the simple method next to it.", "Forecast: error and range coverage. Segments: stability. Offers: hit rate."],
    trap: "Judging a model on the data it learned from.",
    terms: ["backtest", "baseline", "bias", "importance", "ari"], next: { to: "/outlook", label: "Forecast the business" },
  },
  "/outlook": {
    answers: "Where are total sales heading?",
    read: ["Pick the measure and how far ahead.", "The leaderboard shows which method won on past data; the shaded band is the 80% range."],
    trap: "A narrow-looking line far into the future. Read the band, not the line.",
    terms: ["backtest", "mase", "coverage"], next: { to: "/lab", label: "Dig into drivers" },
  },
  "/lab": {
    answers: "What does a specific statistical analysis say about this data?",
    read: ["Pick an analysis on the left; it is pre-filled.", "Run it, read 'What it says', then change one input and compare."],
    trap: "Running analyses until one looks interesting, then presenting only that one.",
    terms: ["regression", "r2", "anova", "chisquare", "multiple"], next: { to: "/cases", label: "Make a decision" },
  },
  "/cases": {
    answers: "What would I recommend, and how sure am I?",
    read: ["Each case goes from question to recommendation using live figures.", "Open one and print it, or save it as a PDF."],
    trap: "A confident recommendation that leaves out what the analysis cannot show.",
    terms: ["effect", "ci", "uplift"], next: { to: "/planner", label: "Plan the flyer" },
  },
  "/planner": {
    answers: "What should be in the coming flyers?",
    read: ["Pick a goal, then arrange offers: drag them, or use the buttons.", "The dark bar shows what your last change did to revenue, margin and budget.", "The analytics tab shows what past promotions did."],
    trap: "Counting revenue uplift as success when margin fell.",
    terms: ["uplift", "margin", "elasticity", "wape"], next: { to: "/flyer", label: "Preview the flyer" },
  },
  "/flyer": {
    answers: "What does the shopper actually see?",
    read: ["Shopper view: browse the deals.", "Planner view: why each product and discount was chosen."],
    trap: "Good analysis that produces a flyer a shopper would not recognise.",
    terms: ["uplift", "margin"],
  },
  "/analyst": {
    answers: "Can I ask in everyday words?",
    read: ["Ask one thing at a time.", "Open what it used, to check which analysis produced the answer."],
    trap: "Accepting an answer without checking which data and method were used.",
    terms: ["baseline"],
  },
};
