// Real retail questions and the statistics that answer them.

import type { useFacts } from "./api";

export type Fact = keyof ReturnType<typeof useFacts>;
export interface Case {
  question: string; who: string; method: string; how: string; trap: string;
  to: string; open: string; fact?: Fact; topic: Topic;
}
export const TOPICS = ["All", "Forecasting", "Testing", "Customers", "Products", "Explaining"] as const;
export type Topic = Exclude<(typeof TOPICS)[number], "All">;

export const CASES: Case[] = [
  {
    topic: "Forecasting", question: "How much will we sell next week?", who: "Supply planner",
    method: "Gradient boosted regression with quantile ranges",
    how: "A model learns from past weeks, season, price and promotions. A second pair of models gives a low and high case.",
    trap: "Judge it only on weeks it never saw, and always against a simple guess.",
    to: "/forecast", open: "Demand forecast", fact: "forecast",
  },
  {
    topic: "Forecasting", question: "How far ahead can we trust a forecast?", who: "Category manager",
    method: "Backtesting by forecast horizon",
    how: "Pretend it is an earlier date, forecast 1 to 12 weeks ahead, then compare with what happened.",
    trap: "One average hides that far weeks are usually worse than near ones.",
    to: "/planner?tab=analytics", open: "Planner analytics", fact: "horizon",
  },
  {
    topic: "Testing", question: "Did last year's promotions work?", who: "Category manager",
    method: "Comparison against a baseline",
    how: "Each promotion week is compared with the same product's ordinary weeks around it: units, margin, the week after.",
    trap: "More units is not more profit. This is also not an experiment: other things may have changed.",
    to: "/planner?tab=analytics", open: "Promotion analytics", fact: "promotions",
  },
  {
    topic: "Testing", question: "Would a new offer really change behaviour?", who: "Marketing",
    method: "A/B test: two-proportion z-test, power, sample size",
    how: "Randomly split shoppers, decide the size in advance, compare the share who buy.",
    trap: "Peeking at the result and stopping early creates effects out of nothing.",
    to: "/experiments", open: "A/B experiments",
  },
  {
    topic: "Testing", question: "Do these groups really differ?", who: "Analyst",
    method: "t-test, ANOVA, chi-square",
    how: "Asks how often chance alone would produce a difference this large.",
    trap: "With lots of data, tiny and useless differences become significant. Look at the size too.",
    to: "/lab?analysis=group_comparison", open: "Compare groups",
  },
  {
    topic: "Customers", question: "What kinds of shoppers do we have?", who: "Marketing",
    method: "k-means clustering, chosen by silhouette score",
    how: "Shoppers with similar habits are grouped; the number of groups is picked from the data.",
    trap: "Clusters are a useful summary, not facts of nature. A different feature list gives different groups.",
    to: "/segments", open: "Customer segments", fact: "segments",
  },
  {
    topic: "Customers", question: "What should we offer each shopper?", who: "Loyalty team",
    method: "Classification (propensity model)",
    how: "Predicts whether a shopper will buy a product in the next four weeks, from earlier windows with known answers.",
    trap: "Letting future information into the inputs makes any model look brilliant.",
    to: "/customers", open: "Customers and offers", fact: "offers",
  },
  {
    topic: "Customers", question: "Who might stop coming?", who: "Loyalty team",
    method: "Churn classification, ROC AUC, precision and recall",
    how: "Ranks shoppers by risk using their past visits.",
    trap: "When few shoppers leave, high accuracy is easy and means little.",
    to: "/lab?analysis=classification", open: "Churn prediction",
  },
  {
    topic: "Products", question: "What is bought together?", who: "Store layout",
    method: "Market basket analysis: support, confidence, lift",
    how: "Finds pairs that appear together more often than popularity alone explains.",
    trap: "Rare pairs can show a huge lift by luck.",
    to: "/lab?analysis=basket", open: "Basket analysis",
  },
  {
    topic: "Products", question: "Which few products carry the business?", who: "Category manager",
    method: "Pareto and ABC/XYZ classes",
    how: "Sorts products by share of revenue and by how steady their demand is.",
    trap: "A small seller can still be why somebody visits.",
    to: "/lab?analysis=pareto", open: "Pareto analysis",
  },
  {
    topic: "Explaining", question: "How sensitive are shoppers to price?", who: "Pricing",
    method: "Price elasticity (log-log regression)",
    how: "Estimates the percent change in units for a one percent change in price.",
    trap: "If prices were cut when demand was high anyway, the estimate is biased.",
    to: "/lab?analysis=price_elasticity", open: "Price elasticity",
  },
  {
    topic: "Explaining", question: "What goes with higher sales?", who: "Analyst",
    method: "Linear regression",
    how: "Splits the differences in a number into the parts that move with each input.",
    trap: "A coefficient describes what goes together, not what causes what.",
    to: "/lab?analysis=linear_regression", open: "Linear regression",
  },
  {
    topic: "Explaining", question: "Is it growth, or just the season?", who: "Management",
    method: "Time-series decomposition (STL)",
    how: "Separates a series into trend, repeating pattern and what is left over.",
    trap: "With only two years of data the season is estimated from very few examples.",
    to: "/lab?analysis=decomposition", open: "Trend and season",
  },
  {
    topic: "Explaining", question: "Was yesterday unusual?", who: "Operations",
    method: "Anomaly detection",
    how: "Compares a day with the same weekday in nearby weeks.",
    trap: "Holidays look like anomalies unless the method knows about them.",
    to: "/lab?analysis=anomalies", open: "Anomaly detection",
  },
];
