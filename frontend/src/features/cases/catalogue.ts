export interface CaseInfo {
  id: string; question: string; asker: string; skills: string; data: string; method: string[];
  open: { to: string; label: string };
}

export const CASES: CaseInfo[] = [
  {
    id: "promotions", question: "Are our promotions earning money, and how deep should they be?", asker: "Category manager",
    skills: "Effect measurement, baselines, margin analysis",
    data: "Weekly units, price and cost per product across 104 weeks (sales simulated).",
    method: [
      "Define a normal week for each product from its weeks without a promotion.",
      "Measure uplift as promotion units against that baseline.",
      "Turn units into money: extra revenue, and margin after the discount is also given to shoppers who would have bought anyway.",
      "Compare discount depths on both.",
    ],
    open: { to: "/planner", label: "Open the flyer planner" },
  },
  {
    id: "ordering", question: "Can the stores order from the forecast instead of from last week's sales?", asker: "Supply chain lead",
    skills: "Backtesting, error metrics, prediction intervals",
    data: "Weekly units for every store and product; the last weeks are held back for testing (sales simulated).",
    method: [
      "Train only on weeks before the test period.",
      "Forecast the held-back weeks and compare with what was sold.",
      "Score the model and three simple rules with the same measure (WAPE) and check bias.",
      "Check how often reality fell inside the 80% range.",
    ],
    open: { to: "/forecast", label: "Open the demand forecast" },
  },
  {
    id: "planning", question: "How far ahead can the flyer be planned?", asker: "Commercial planner",
    skills: "Forecast horizons, decision timing",
    data: "Backtest of the demand model over the last 12 weeks, scored by weeks ahead (sales simulated).",
    method: [
      "Forecast each past week from 1 to 12 weeks earlier.",
      "Score every distance separately and against a simple rule.",
      "Match the error at each distance to the decision that is taken then.",
    ],
    open: { to: "/planner", label: "Open the flyer planner" },
  },
  {
    id: "offers", question: "Are personal offers worth building a model for?", asker: "Loyalty programme owner",
    skills: "Offline evaluation, baselines, experiment design",
    data: "3,600 simulated shoppers; the last four weeks are hidden from the recommender and used to score it.",
    method: [
      "Recommend products to each shopper using only earlier weeks.",
      "Count how often the shopper then bought a recommended product (hit rate).",
      "Do the same for simple rules, including 'recommend what they bought before' and random.",
      "Size the A/B test that would settle whether the model is worth it.",
    ],
    open: { to: "/experiments", label: "Open the experiment planner" },
  },
  {
    id: "segments", question: "Should marketing treat groups of shoppers differently?", asker: "Marketing manager",
    skills: "Clustering, validation, communicating uncertainty",
    data: "16 behaviour measures per simulated shopper.",
    method: [
      "Group shoppers with k-means for 3 to 8 groups.",
      "Choose the number of groups by silhouette score.",
      "Because shoppers are simulated, check the groups against the types used to generate them.",
    ],
    open: { to: "/segments", label: "Open the segments" },
  },
];
