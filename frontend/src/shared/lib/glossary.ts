// Plain-language meanings of every statistical term the app uses. One list, so a word is
// explained the same way wherever it appears.

export type TermGroup = "Describing data" | "Testing" | "Modelling" | "Forecasting" | "Customers" | "Retail";

export interface GlossaryTerm {
  id: string;
  name: string;
  group: TermGroup;
  meaning: string;   // what it is, without jargon
  read: string;      // how to read a value of it
  trap?: string;     // the usual mistake
  formula?: string;
  match?: string[];  // phrases that should link to this term (lower case)
}

export const GLOSSARY: GlossaryTerm[] = [
  // ---- describing data
  { id: "mean", name: "Mean (average)", group: "Describing data", match: ["mean", "average basket"],
    meaning: "All values added up, divided by how many there are.", read: "The balance point of the data.",
    formula: "sum of values / count", trap: "One very large value can drag it far from the typical case. Compare it with the median." },
  { id: "median", name: "Median", group: "Describing data", match: ["median"],
    meaning: "The middle value when the data is sorted.", read: "Half of the values are below it, half above.",
    trap: "It ignores how extreme the extremes are, which sometimes is the thing you care about." },
  { id: "sd", name: "Standard deviation", group: "Describing data", match: ["standard deviation", "spread"],
    meaning: "The typical distance of a value from the mean.", read: "Small means values cluster together; large means they vary a lot.",
    formula: "square root of the average squared distance from the mean" },
  { id: "quartile", name: "Quartiles and IQR", group: "Describing data", match: ["quartile", "interquartile", "iqr"],
    meaning: "The values that cut sorted data into four equal parts. The IQR is the width of the middle half.",
    read: "A value more than 1.5 IQR outside the middle half is worth checking." },
  { id: "skew", name: "Skewness", group: "Describing data", match: ["skewness", "skew"],
    meaning: "Whether the data has a longer tail on one side.", read: "0 is symmetric, above 0 has a long right tail (common for money), below 0 a long left tail." },
  { id: "outlier", name: "Outlier", group: "Describing data", match: ["outlier", "anomaly", "anomalies"],
    meaning: "A value far from the rest.", read: "A question to investigate, not a mistake by default.",
    trap: "Deleting outliers because they spoil a result. A holiday week is real." },
  { id: "correlation", name: "Correlation (r)", group: "Describing data", match: ["correlation"],
    meaning: "How closely two numbers move together in a straight line.", read: "From -1 (opposite) through 0 (no straight-line link) to +1 (together).",
    trap: "Correlation does not show that one causes the other. Ice cream and sunburn both follow the weather." },
  { id: "spearman", name: "Rank correlation (Spearman)", group: "Describing data", match: ["spearman", "rank correlation"],
    meaning: "Correlation computed on the order of the values instead of the values.", read: "Same scale as r. Less affected by outliers and curves." },
  { id: "index", name: "Index (100 = average)", group: "Describing data", match: ["index"],
    meaning: "A value expressed relative to the average, which is set to 100.", read: "120 means 20% above average; 80 means 20% below." },
  { id: "pca", name: "PCA (principal components)", group: "Describing data", match: ["pca"],
    meaning: "Squeezes many measures into a few new axes that keep as much variation as possible.",
    read: "Points close together are alike. The axes themselves have no direct unit.", trap: "Reading meaning into small distances: information was thrown away." },

  // ---- testing
  { id: "pvalue", name: "p-value", group: "Testing", match: ["p-value", "p value", "false alarms"],
    meaning: "If there were really no effect, how often chance alone would give a result at least this extreme.",
    read: "Small (usually below 0.05) means the result is hard to explain by chance.",
    trap: "It is not the probability that the effect is real, and it says nothing about how big the effect is." },
  { id: "significance", name: "Statistically significant", group: "Testing", match: ["significant", "significance"],
    meaning: "The p-value is below the threshold chosen before looking at the data.", read: "Unlikely to be chance alone.",
    trap: "With very large data, tiny useless differences become significant. Check the size too." },
  { id: "ci", name: "Confidence interval", group: "Testing", match: ["confidence interval", "95% range", "interval"],
    meaning: "A range of values compatible with the data, built so that the method captures the truth in 95 of 100 repeats.",
    read: "Narrow = precise. If a difference's interval includes 0, the data cannot rule out no difference." },
  { id: "power", name: "Statistical power", group: "Testing", match: ["statistical power", "power", "chance to find it"],
    meaning: "The chance a study detects an effect that really exists.", read: "80% is the common minimum.",
    trap: "A small study that finds nothing has shown very little." },
  { id: "samplesize", name: "Sample size", group: "Testing", match: ["sample size", "how many shoppers"],
    meaning: "How many observations a study uses.", read: "Halving the detectable effect needs about four times as many." },
  { id: "effect", name: "Effect size", group: "Testing", match: ["effect size", "total effect"],
    meaning: "How big a difference or relationship is, separate from whether it is chance.", read: "Judge it in business terms: euros, units, percentage points." },
  { id: "ttest", name: "t-test", group: "Testing", match: ["t-test", "t test"],
    meaning: "Asks whether two group averages differ by more than chance would explain. This app uses Welch's version, which allows unequal spread.",
    read: "Look at the difference and its interval first, then the p-value." },
  { id: "anova", name: "ANOVA", group: "Testing", match: ["anova"],
    meaning: "One test for whether any of three or more group averages differ.", read: "A small p-value says something differs, not which groups." },
  { id: "chisquare", name: "Chi-square test", group: "Testing", match: ["chi-square", "association test"],
    meaning: "Asks whether two categories are related, by comparing observed counts with the counts expected if they were not.",
    read: "A small p-value means related. Cramér's V says how strongly." , trap: "Unreliable when expected counts are below about 5." },
  { id: "cramer", name: "Cramér's V", group: "Testing", match: ["cramér", "cramer"],
    meaning: "Strength of the link between two categories.", read: "0 is none, 1 is complete. Around 0.1 is weak, 0.3 moderate." },
  { id: "cohen", name: "Cohen's d", group: "Testing", match: ["cohen"],
    meaning: "A difference between two averages measured in standard deviations.", read: "About 0.2 small, 0.5 medium, 0.8 large." },
  { id: "peeking", name: "Peeking", group: "Testing", match: ["peeking", "stop early"],
    meaning: "Checking a test repeatedly and stopping as soon as it looks significant.", read: "It multiplies false alarms: ten looks can turn 5% into about 20%.",
    trap: "Fix the sample size before starting." },
  { id: "multiple", name: "Multiple testing", group: "Testing", match: ["multiple testing", "multiple comparisons"],
    meaning: "Running many tests raises the chance that one looks significant by luck.", read: "With 20 tests of nothing, about one will pass 0.05." },
  { id: "rtm", name: "Regression to the mean", group: "Testing", match: ["regression to the mean"],
    meaning: "An unusually high or low result tends to be followed by a more ordinary one.", read: "Compare with a control group before crediting an action.",
    trap: "Coaching the worst branch, seeing it improve, and thinking the coaching did it." },
  { id: "simpson", name: "Simpson's paradox", group: "Testing", match: ["simpson"],
    meaning: "A pattern in every subgroup can reverse when the groups are combined.", read: "Ask what else differs between the groups being compared." },

  // ---- modelling
  { id: "regression", name: "Linear regression", group: "Modelling", match: ["linear regression", "regression"],
    meaning: "Fits a straight-line formula that predicts one number from others.", read: "Each coefficient is the change in the outcome for one more unit of that input, holding the rest fixed.",
    trap: "A coefficient is not proof of cause." },
  { id: "r2", name: "R² (explained variation)", group: "Modelling", match: ["r²", "r squared", "r-squared"],
    meaning: "The share of the outcome's variation the model accounts for.", read: "0 explains nothing, 1 everything.",
    trap: "It always rises when you add inputs, useful or not. Look at adjusted R²." },
  { id: "residual", name: "Residual", group: "Modelling", match: ["residual"],
    meaning: "Actual value minus predicted value.", read: "Should look like random noise. A pattern means the model is missing something." },
  { id: "backtest", name: "Backtest", group: "Modelling", match: ["backtest", "past tests"],
    meaning: "Pretending to be in the past, predicting what came next, and scoring it.", read: "The honest estimate of how a forecast will do.",
    trap: "Letting any future information leak into the past model." },
  { id: "baseline", name: "Baseline", group: "Modelling", match: ["baseline", "naive"],
    meaning: "A very simple method, such as 'same as last week'.", read: "A model is only worth its complexity if it clearly beats this." },
  { id: "importance", name: "Permutation importance", group: "Modelling", match: ["permutation importance", "relies on"],
    meaning: "How much the error grows when one input is shuffled.", read: "Longer bar = the model depends on it more.", trap: "Related inputs can share and hide each other's importance." },
  { id: "auc", name: "ROC AUC", group: "Modelling", match: ["roc auc", "auc"],
    meaning: "The chance a model ranks a random positive case above a random negative one.", read: "0.5 is guessing, 1.0 is perfect." },
  { id: "precision", name: "Precision and recall", group: "Modelling", match: ["precision", "recall"],
    meaning: "Precision: of those flagged, how many were right. Recall: of all real cases, how many were flagged.", read: "Raising one usually lowers the other." },
  { id: "clustering", name: "Clustering (k-means)", group: "Modelling", match: ["k-means", "clustering", "segments"],
    meaning: "Groups records that are alike, without being told the groups in advance.", read: "Describe each group by what makes it different.",
    trap: "It will return groups even when the data has none." },
  { id: "silhouette", name: "Silhouette score", group: "Modelling", match: ["silhouette"],
    meaning: "How much closer records are to their own group than to the next one.", read: "Near 1 well separated, near 0 overlapping." },
  { id: "ari", name: "Adjusted Rand index", group: "Modelling", match: ["adjusted rand", "real customer types"],
    meaning: "How well two groupings agree, corrected for chance.", read: "1 identical, 0 no better than random." },

  // ---- forecasting
  { id: "wape", name: "WAPE (forecast error)", group: "Forecasting", match: ["wape", "forecast error", "model error", "backtest error", "error by"],
    meaning: "Total size of all misses divided by total actual sales.", read: "16% means misses add up to 16% of sales. Lower is better.",
    formula: "sum |actual - forecast| / sum actual", trap: "High-volume products dominate it; small products can be badly wrong unnoticed." },
  { id: "bias", name: "Forecast bias", group: "Forecasting", match: ["bias"],
    meaning: "Whether forecasts lean high or low on average.", read: "+4% means over-forecasting by 4% overall.", trap: "A forecast can have no bias and still be very wrong in both directions." },
  { id: "mase", name: "MASE", group: "Forecasting", match: ["mase"],
    meaning: "Forecast error compared with the error of repeating last season.", read: "Below 1 beats the simple method." },
  { id: "coverage", name: "Interval coverage", group: "Forecasting", match: ["coverage", "80% range"],
    meaning: "How often the actual value fell inside the forecast range.", read: "An 80% range should contain the truth about 80% of the time." },
  { id: "horizon", name: "Forecast horizon", group: "Forecasting", match: ["horizon", "weeks ahead", "steps ahead"],
    meaning: "How far into the future a forecast reaches.", read: "Error normally grows with distance." },
  { id: "seasonality", name: "Trend and seasonality", group: "Forecasting", match: ["seasonality", "stl", "through the year", "trend"],
    meaning: "Trend is the long-run direction; seasonality is the pattern that repeats each week or year.", read: "Remove both before calling a week unusual." },

  // ---- customers
  { id: "rfm", name: "RFM", group: "Customers", match: ["rfm"],
    meaning: "Scores customers on Recency, Frequency and Monetary value.", read: "Recent, frequent, high-spending customers are the most engaged." },
  { id: "cohort", name: "Cohort retention", group: "Customers", match: ["cohort", "retention"],
    meaning: "Follows people who started in the same period and counts how many are still active later.", read: "Compare rows at the same age, not at the same date." },
  { id: "churn", name: "Churn", group: "Customers", match: ["churn", "win-back"],
    meaning: "A customer who stops buying.", read: "In a shop it has to be defined, for example no visit for 8 weeks." },
  { id: "hitrate", name: "Hit rate", group: "Customers", match: ["hit rate", "do customers buy"],
    meaning: "The share of recommendations the customer actually bought.", read: "Only meaningful next to the hit rate of a simple alternative." },
  { id: "basket", name: "Market basket: support, confidence, lift", group: "Customers", match: ["market basket", "lift"],
    meaning: "Which products are bought together. Support: how common the pair is. Confidence: how often B follows A. Lift: compared with chance.",
    read: "Lift above 1 means bought together more than chance.", trap: "High lift on a very rare pair is often noise." },

  // ---- retail
  { id: "uplift", name: "Promotion uplift", group: "Retail", match: ["uplift", "extra revenue"],
    meaning: "Extra units sold compared with a normal week.", read: "76% means sales were 1.76 times normal.",
    trap: "Extra units are not extra profit: the discount applies to units that would have sold anyway." },
  { id: "margin", name: "Gross margin", group: "Retail", match: ["margin"],
    meaning: "Sales price minus what the product cost the shop.", read: "The money a promotion must grow, not only revenue." },
  { id: "elasticity", name: "Price elasticity", group: "Retail", match: ["elasticity"],
    meaning: "The percentage change in units for a 1% change in price.", read: "-2 means a 1% lower price sells about 2% more.",
    trap: "Estimates from promotions describe temporary discounts, not permanent price changes." },
  { id: "pareto", name: "Pareto and ABC/XYZ", group: "Retail", match: ["pareto", "abc"],
    meaning: "ABC ranks products by sales value; XYZ by how steady their demand is.", read: "AX: important and predictable. CZ: minor and erratic." },
  { id: "cover", name: "Stock cover", group: "Retail", match: ["stock cover", "cover"],
    meaning: "Stock on hand divided by expected weekly demand.", read: "0.5 means about half a week of sales is left." },
  { id: "kpi", name: "KPI", group: "Retail", match: ["kpi"],
    meaning: "A key measure followed against a target.", read: "Each should change a decision when it moves." },
];

export const termById = (id: string) => GLOSSARY.find((t) => t.id === id);

const PHRASES = GLOSSARY.flatMap((term) => (term.match ?? [term.name.toLowerCase()]).map((phrase) => ({ phrase, term })))
  .sort((a, b) => b.phrase.length - a.phrase.length);   // longest first, so "linear regression" wins

const escaped = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** The first glossary phrase inside a piece of text, as whole words. */
export function findTerm(text: string): { start: number; end: number; term: GlossaryTerm } | null {
  for (const { phrase, term } of PHRASES) {
    const found = new RegExp(`(?<![\\p{L}\\d])${escaped(phrase)}(?![\\p{L}\\d])`, "iu").exec(text);
    if (found) return { start: found.index, end: found.index + found[0].length, term };
  }
  return null;
}
