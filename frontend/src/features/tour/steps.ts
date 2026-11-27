// The stops of the guided tour: where to go, what to point at, and which statistics are at work.

export interface Step {
  title: string; body: string; path?: string; target?: string; statistics?: string;
}

export const STEPS: Step[] = [
  {
    title: "Welcome",
    body: "This is a learning project that shows real-world uses of statistics in a supermarket business. "
      + "Stores and products come from open data; the shoppers, their receipts, stock and costs are simulated. "
      + "It is an unofficial study, not affiliated with Albert Heijn.",
  },
  {
    title: "Overview", path: "/", target: "main .kpi-grid",
    body: "The headline numbers: what sold, and how it compares with the weeks before.",
    statistics: "Descriptive statistics and period comparisons",
  },
  {
    title: "Demand forecast", path: "/forecast", target: "main .page-header",
    body: "How much will each store sell? Each forecast comes with a low and high case, and is checked against a simple guess.",
    statistics: "Regression with gradient boosting, quantiles, forecast error",
  },
  {
    title: "Customer segments", path: "/segments", target: "main .page-header",
    body: "Shoppers with similar habits are grouped so they can be served differently.",
    statistics: "k-means clustering, silhouette score",
  },
  {
    title: "Customers and offers", path: "/customers", target: "main .page-header",
    body: "Pick a shopper and see which offers the model suggests, with a reason for each.",
    statistics: "Classification, association between products",
  },
  {
    title: "Weekly flyer", path: "/flyer", target: "main .shop-bar",
    body: "The result as a shopper would see it. Search, filter and build a pretend shopping list.",
    statistics: "Predicted demand at different discounts",
  },
  {
    title: "Flyer planner", path: "/planner", target: "main .planner-tabs",
    body: "Draft the next flyers, check what past promotions really did, and publish next week's draft.",
    statistics: "Baselines, uplift, optimisation under rules",
  },
  {
    title: "A/B experiments", path: "/experiments", target: "main .card",
    body: "Size a test, then run it thousands of times and watch chance create effects that are not there.",
    statistics: "Hypothesis tests, power, false alarms, peeking",
  },
  {
    title: "Analytics lab", path: "/lab", target: "main .data-tables",
    body: "Run classic analyses yourself. Each one is filled in, so one click gives a result.",
    statistics: "t-test, ANOVA, chi-square, regression, elasticity, time series",
  },
  {
    title: "Statistics in practice", path: "/statistics", target: "main .topic-chips",
    body: "The map of the project: a business question, the method that answers it, what can fool you, and where to try it. A good place to start.",
    statistics: "All of the above",
  },
];
