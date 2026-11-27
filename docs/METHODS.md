# Methods guide

What every technique in this project does, how to read its result and where it can mislead.
All figures come from **simulated shoppers**; they show that a method works, not how Albert Heijn performs.

## How to explain any result

1. What business question does it answer?
2. What data goes in, and what is one row?
3. What is the method, in one sentence?
4. How was it checked on data it had not seen?
5. What decision would change, and what could make the answer wrong?

## Data preparation

The pipeline writes four analysis tables ("marts") as Parquet files, read with DuckDB.

| Table | One row is | Used for |
|---|---|---|
| `sales_lines` | one product on one receipt | RFM, cohorts, Pareto, basket analysis, anomalies |
| `baskets` | one visit | descriptive statistics |
| `weekly_product` | product, branch, week | elasticity, promotion effect, ABC/XYZ |
| `customers` | one customer, measured before a cut-off date | regression, clustering, churn |

Code: `features/warehouse/domain/marts.py`.

## Forecasting (Business outlook)

**Question:** what will revenue, margin or units be in the coming days, weeks or months?

**Models compared:** naive, seasonal naive, drift, exponential smoothing, SARIMA, theta, ridge regression
on lags, gradient boosting, and an average of the best three.

**Rolling-origin backtest.** The model is fitted on the past up to a point, predicts the next steps, and the
point then moves forward. It never sees what it predicts. The model with the lowest **MASE** wins.

| Measure | Meaning |
|---|---|
| MASE | error divided by the error of "same as last time" in the history; below 1 is better than that |
| WAPE | total absolute error as a share of total actual value |
| RMSE | like the average error, but large misses weigh more |
| Skill vs naive | how much smaller the error is than the naive model's |

**Ranges.** The 80% and 95% ranges are sized from the model's own backtest errors (conformal-style) and widen
with distance.

**Be careful:** the same backtest chooses the model and reports its error, so the error is a little optimistic.
With less than two years of data the yearly pattern is unreliable. Ranges beyond the tested steps are extrapolated.

Code: `features/outlook/domain/backtest.py`, `engine.py`, `infrastructure/models.py`.

## Quarterly performance

Quarter on quarter (QoQ) and year on year (YoY) growth. Only complete quarters are compared. The expected
total of the running quarter is actual days plus the weekly forecast for the rest. Its range adds up weekly
ranges, which overstates uncertainty.

**Be careful:** much of the growth in 2025 comes from simulated customers who join late.

## Customer analyses

- **RFM.** Customers are scored 1 to 5 on how recently, how often and how much they buy, then named
  (Champions, Loyal, At risk...). Scores are relative: a fifth of customers always scores lowest.
- **Cohort retention.** Customers are grouped by their first month; the table shows who returns later.
- **K-means clustering.** Finds groups of similar customers. Features are standardised first, and the number
  of groups is chosen by **silhouette score** (how well separated they are). Clusters are descriptions, not facts.

## Product analyses

- **Pareto / ABC.** A = items making up the first 80% of value, B the next 15%, C the rest.
- **ABC/XYZ.** Adds how predictable weekly demand is (standard deviation divided by mean). X is steady, Z erratic.
- **Market basket.** *Support*: share of visits containing both. *Confidence*: of visits with the first,
  share with the second. *Lift*: confidence compared with chance; above 1 means bought together more than chance.

## Statistics

- **Descriptive.** Mean, median, spread, skew and a histogram.
- **Correlation.** Pearson, from -1 to 1. It measures straight-line association, not cause.
- **t-test / ANOVA.** Do group averages differ? With thousands of rows tiny differences become
  "significant", so read the size of the difference too.
- **Chi-square.** Are two categories related?

## Linear regression

Explains a number (for example total spend) from several columns.

| Output | How to read it |
|---|---|
| Coefficient | change in the outcome when this predictor rises by one, others held equal |
| p-value, 95% interval | whether the effect can be told apart from zero |
| R squared | share of variation explained |
| Cross-validated RMSE | typical error on unseen rows |
| VIF | above about 10, predictors overlap and single coefficients are unstable |
| Breusch-Pagan | tests constant error variance; robust (HC3) standard errors are used either way |

**Be careful:** association, not cause.

## Classification: will a customer stop coming?

Logistic regression, random forest and gradient boosting are compared by cross-validation; the winner is
tested once on a held-out quarter of the rows.

**The label.** Only customers who visited in the 28 days before the cut-off are scored; "lapsed" means no
visit in the 56 days after it. An earlier version also scored people who had already stopped and showed an
ROC AUC of about 0.92. That was inflated. After the fix it is about **0.78**.

**Be careful:** lapsing is rare (about 2.6%), so precision is low (about 8%). It is a ranking for a cheap
action, such as an e-mail, not a verdict about a person.

## Time series and monitoring

- **STL.** Splits a weekly series into trend, yearly pattern and remainder.
- **Anomaly detection.** Flags days far from the same weekday in nearby weeks.

## Pricing and promotions

- **Price elasticity.** Log-log regression with a separate intercept per product and branch. -2 means a 1% lower
  price goes with about 2% more units. **Be careful:** price changes here are simulated promotions only.
- **Promotion effect.** Average promotion week against average normal week. It ignores cannibalisation
  (sales taken from other products) and stock-piling.
- **What-if.** Arithmetic on your assumed price, volume and cost changes. It predicts nothing by itself.

## Weekly flyer and personal offers

The rules are in the README and at the top of `features/flyer/domain/selection.py`. The shopper view shows the
model's picks plus the promotions already on the calendar for that week. "Selling fast at your branch" appears
when the branch's expected demand is above its simulated stock.

## Flyer planner

- **Forecast further ahead.** The same kind of demand model is trained for 1, 2, 3, 4, 6, 8, 10 and 12 weeks ahead.
  The error per week ahead is shown on the planner's analytics tab.
- **Event boosts.** Each Dutch retail event lists the products it affects and a demand boost on top of the
  forecast. Dates follow calendar rules; school holidays are the government.nl advisory dates. **The boosts are
  planning assumptions, not measurements**, and December may be counted twice.
- **Net margin.** Extra margin of the promoted product, minus the assumed margin lost because shoppers switch from
  other products (cannibalisation) or buy now instead of later (pull-forward).
- **Score.** A weighted mix of net margin, extra revenue, extra units, surplus stock and event fit. Stock counts
  fully in the first week and fades to nothing after four weeks, because only today's stock is known.
- **Drafting.** Greedy, week by week: it is easy to explain but not guaranteed to be the best possible plan.
- **Order-by date.** Week start minus the lead time you set for fresh and other products.
- **"Was" price check.** Flags offers promoted in the 30 days before. The ACM guideline says a crossed-out price
  must be the lowest of that period, with exceptions. This is a reminder, not legal advice.
- **Promotion review.** A promotion week is compared with the same product's average in weeks without a promotion,
  within 6 weeks either side. **Be careful:** it is an observed comparison, not an experiment.

## A/B experiments

Group A sees nothing new, group B gets the offer; the measure is the share of each group that buys.
The test is a two-sided two-proportion z-test.

- **Sample size** is worked out before the test from the share who buy today, the smallest lift worth finding,
  the significance level and the power (the chance of finding that lift if it is real).
  Textbook check: 10% to 12% at 5% significance and 80% power needs 3,841 shoppers in each group.
- **Simulation.** The same experiment is run thousands of times with made-up shoppers whose true behaviour is
  known, so you can see how often chance alone gives a "significant" result.
- **Peeking.** Checking repeatedly and stopping at the first significant result raises false alarms; with ten
  checks they go from about 5% to about 20%.
- **Be careful:** nobody is really assigned to a group here. A real test needs random assignment, one decision
  fixed in advance and a run long enough to cover the weekly shopping pattern.

## KPIs

Each target is compared with the latest complete month; the status shows on track, close or off track.

## AI analyst

A question is answered by calling the same tools as the pages (SQL, charts, forecasts, analyses). SQL is
checked to be a single read-only `SELECT` and runs in a sandbox with time and memory limits. Without an API key
a rule-based planner answers common questions; with `ANTHROPIC_API_KEY` set, Claude chooses the tools. Check
the listed steps before trusting an answer.
