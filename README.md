# Albert Heijn Analytics Study

**A learning project to learn statistics, forecasting and analytics through real retail use cases.** It is built on real store and product data from open sources, with **simulated shoppers and sales**. Two tabs share the same pages: **Analytics** to do the work, starting with flyer planning, and **Learn** to study it as the six steps of an analysis: **Question → Data → Explore → Test → Model → Decide**. Every page can explain what it answers, how to read it and what can fool you.

![Python](https://img.shields.io/badge/Python-FastAPI-3776AB) ![React](https://img.shields.io/badge/React-TypeScript-3178C6) ![Models](https://img.shields.io/badge/models-scikit--learn%20%C2%B7%20statsmodels-F7931E) ![Architecture](https://img.shields.io/badge/architecture-clean%2C%20test--enforced-15803D) ![Data](https://img.shields.io/badge/shoppers-simulated-b45309)

> [!IMPORTANT]
> **Unofficial study.** Not affiliated with, endorsed by or connected to Albert Heijn or Ahold Delhaize. Branches and products come from open data; **shoppers, receipts, stock and costs are simulated**, so no number here describes the real company. The shopper pages are a mock-up: nothing can be ordered and no personal or payment data is asked for.

### ▶ [Try the live app](https://albert-heijn-analytics-study.onrender.com)

A read-only demo on a small free server: if nobody has visited for a while, the first load takes a minute or so.

### ▶ [Open the interactive infographic](https://emelian-chkaira.github.io/albert-heijn-analytics-study/)

![From open and simulated data, through statistics, to business decisions](docs/assets/overview.svg)

## What you can do with it

| | |
|---|---|
| **Plan the next flyers** | Pick a goal and compare four strategies, drag offers in and out or onto another week, watch revenue, margin and budget move with every change, undo, check the price rule and order dates, preview as a shopper. |
| **Analyse your own CSV** | A data quality check, a scan for relationships that survive a multiple-testing correction, the right test for any two columns, trends, regression and a printable report. It runs in the browser: the file is not uploaded. |
| **Read five case studies** | Promotions, ordering, planning horizon, personal offers, segments: each with a recommendation, a confidence level, evidence, limits and next steps. Print or save as PDF. |
| **Play with six traps** | Sampling, confidence intervals, multiple testing, regression to the mean, Simpson's paradox, mean against median. |
| **Look up any term** | Underlined words open a plain explanation; a glossary lists them all. |
| **Explore the business** | Dashboard, branches, segments, forecasting, A/B test planning, flyer planning and 18 ready-made analyses. |

The statistics behind the CSV page are written for this project and **checked against SciPy and statsmodels** in automated tests ([`frontend/tests`](frontend/tests)).

## A look inside

| **Analytics**: next week's flyer and the business | **Flyer planner**: pick a goal |
|---|---|
| ![Analytics home with next week's offers and business figures](docs/assets/analytics.jpg) | ![Four flyer strategies and the weeks ahead](docs/assets/planner.jpg) |
| **Arrange the flyer**: drag, change, undo | **Weekly flyer**, as a shopper |
| ![Flyer board with offer cards, product shelf and the effect of the last change](docs/assets/board.jpg) | ![Shopper flyer with deals and a practice loyalty card](docs/assets/flyer.jpg) |
| **Learn**: the six steps | Analyse your own CSV |
| ![Learn page with the six steps from question to decision](docs/assets/home.jpg) | ![A statistical test explained in plain words with its chart](docs/assets/workbench.jpg) |
| **Case studies**: a recommendation with its evidence | **Concept simulators**: see the trap happen |
| ![Case study on whether promotions earn money](docs/assets/case.jpg) | ![Regression to the mean shown with sixty branches](docs/assets/concepts.jpg) |
| **Interactive tour**: follow the arrow and try things | **A/B experiments**: what chance alone can do |
| ![Tour arrow pointing at a slider](docs/assets/tour.jpg) | ![Simulation of 2,000 experiments with false alarms from peeking](docs/assets/experiments.jpg) |
| **Pick a method**: question, method, trap | |
| ![Fourteen retail questions with the method that answers each](docs/assets/statistics.jpg) | |

## What you can learn here

| Business question | Method | Where in the app |
|---|---|---|
| How much will we sell next week? | Gradient boosted regression, quantile ranges | Demand forecast |
| How far ahead can we trust that? | Backtesting by horizon | Flyer planner → analytics |
| Did the promotions work? | Comparison against a baseline | Flyer planner → analytics |
| Would a new offer change behaviour? | Two-proportion z-test, power, sample size, peeking | **A/B experiments** |
| Do these groups really differ? | t-test, ANOVA, chi-square | Analytics lab |
| What kinds of shoppers are there? | k-means, silhouette score | Customer segments |
| What should each shopper be offered? | Propensity classification | Customers & offers |
| Who might stop coming? | Churn classification, ROC AUC | Analytics lab |
| What is bought together? | Market basket: support, confidence, lift | Analytics lab |
| How price-sensitive are shoppers? | Log-log elasticity regression | Analytics lab |
| Is it growth or the season? | STL decomposition, 8 forecasting models | Analytics lab, Business outlook |

The **Pick a method** page lists 14 such cases, each with what can fool you and a link to try it. How to read every technique: [methods guide](docs/METHODS.md).

<details>
<summary><b>Everything else in the app</b></summary>

| Question | Answered by |
|---|---|
| How is each branch doing, and what should it do this week? | **Branches**: trend, mix against the network, stock alerts, written findings |
| What does next week's flyer look like to a customer? | **Weekly flyer**, shopper view: departments, search, personal deals, shopping list, practice pick-up order |
| Which products go in, at what discount, and why? | **Weekly flyer**, planner view |
| What should the next flyers be? | **Flyer planner**: strategies, drag and drop, priorities, rules, budget, Dutch retail calendar, order-by dates, save, compare, CSV, publish next week's draft to the shopper flyer |
| How did the last quarters go, and what is expected? | **Quarterly performance**, **Business outlook** |
| Are we on target? | **KPIs and targets**, **My dashboard** |
| Can I just ask? | **AI analyst** (works without a key; uses Claude when `ANTHROPIC_API_KEY` is set) |
| Can I query or add my own data? | **Data and SQL**: read-only SQL, export, CSV or Excel upload, PDF briefing |
| What data is this, and which part is real? | **Dataset**: all 18 data tables with an origin badge |
| Where is this documented? | **Document search** by meaning (embeddings run locally; retrieval only) |

Light, dark and automatic themes; works at phone width.
</details>

## Results

Measured on data the models did not see during training. All on simulated shoppers.

| Model | Result | Compared with |
|---|---|---|
| Demand forecast (WAPE, lower is better) | **16.6%** | 25.6% moving average, 30.9% same as last week |
| Forecast 12 weeks ahead | **18.1%** | 16.4% one week ahead; naive 30–34% |
| Segmentation | **6 segments**, adjusted Rand index 0.92 | 0 would be random |
| Offer ranking (hit rate) | **42.2%** | 17.0% random, 41.0% own history only |
| Past promotions | **10.5%** earned extra margin | median unit uplift 76% |

<details>
<summary><b>Forecast, offers and promotions in detail</b></summary>

**Forecast** (backtest on the last 12 weeks, 636 store-product series)

| Method | WAPE |
|---|---|
| **Gradient boosting model** | **16.6%** |
| 4-week moving average | 25.6% |
| Naive: same as last week | 30.9% |
| Same week last year | 31.8% |

The model removes 35% of the error of the best simple baseline. Bias is +4.3%. The 80% range contains the true value 74.5% of the time, so it is somewhat too narrow.

**Offers** (hide the last 4 weeks, recommend 3 products outside each customer's current basket; 3,198 customers judged)

| Ranking | Hit rate |
|---|---|
| **Learned propensity model (used in the app)** | **42.2%** |
| Own purchase history only | 41.0% |
| Hand-weighted blend of three signals | 39.7% |
| Similar products only | 18.0% |
| Segment popularity only | 17.1% |
| Random products | 17.0% |
| Most popular products | 16.2% |

The learned model is 1.2 points ahead of own history alone, within the noise of this test (about ±0.9 points), so I do not claim it beats it. The test shows the ranking finds real interest; it does not measure the effect of the discount, which needs a live A/B test.

**Weekly flyer** (12 model picks for the week of 9 Nov 2026): 8 margin drivers add about EUR 149 gross margin, 4 labelled traffic builders cost about EUR 145 to win about EUR 1,300 extra revenue. The net gain is close to zero.

**Promotions:** of 660 past promotion weeks only 10.5% earned extra margin; together they cost about EUR 59,000 margin for EUR 247,000 extra revenue.

That is a finding, not a bug: at these margins most promotions do not pay for themselves.
</details>

## Data: what is real and what is not

| Data | Source | Real? |
|---|---|---|
| 12 branches (name, address, coordinates) | OpenStreetMap | Real |
| 53 products (name, brand, barcode, size, Nutri-Score) | Open Food Facts | Real |
| Shelf prices | Open Prices | Real for 18, estimated for 35 (flagged in the app) |
| Branch type and who lives nearby | My assumption | **Assumed / simulated** |
| 3,600 shoppers, 1,623,411 receipt lines, 104 weeks | `sales/infrastructure/simulated_shoppers.py` | **Simulated** |
| Stock levels, product costs | Simulation, fixed margin per category | **Simulated** |

No retailer publishes who bought what, so the receipts are simulated. The simulated shoppers sit behind an interface (`ShopperSource`), so real receipts could replace them without changing the rest of the code. **Every branch difference in the app comes from my assumptions, not from measured behaviour.**

## Run it

Requirements: [uv](https://docs.astral.sh/uv/) and Node.js 20+ (the frontend tests need 22.18+).

```bash
# 1. Backend: install, build the data and models (about 2 minutes), start the API
cd backend
uv sync
uv run python -m grocery.pipeline.run
uv run uvicorn grocery.api.app:app --reload
```

```bash
# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. An interactive tour starts on the first visit. The app opens on the Analytics tab. API documentation: http://localhost:8000/docs, or [docs/api-reference.md](docs/api-reference.md) with real example responses.

<details>
<summary><b>Docker, PostgreSQL, document search, Claude</b></summary>

**Docker** (PostgreSQL + API + nginx), then open http://localhost:8080:

```bash
docker compose up --build
```

The first start takes about two minutes. Port 8000 must be free. After changing code, run with `--build` again.

**PostgreSQL without Docker:** copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL` (the default is a local SQLite file).

**Document search** needs its index, which every pipeline run clears: `uv run python -m grocery.pipeline.index_docs`.

**AI analyst with Claude (optional):** set `ANTHROPIC_API_KEY` in `backend/.env`. Your questions and the query results the model asks for are then sent to Anthropic, and usage is billed to your account.
</details>

<details>
<summary><b>Put a public demo online (Render)</b></summary>

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/emelian-chkaira/albert-heijn-analytics-study)

[`render.yaml`](render.yaml) describes one free web service built from the root `Dockerfile`: the pages, the
API, the data and the models in one container. It starts in **public demo mode**: visitors can explore and
calculate, but cannot save, upload, publish or delete, and the AI analyst never calls a paid service.

Limits of the free server (512 MB of memory, very little processor time):

- Document search is switched off, and each SQL query may use only a little memory.
- Heavy calculations run one at a time, and some take a long while.
- It sleeps after 15 minutes without visitors, so the next visit takes a minute or more.
- It may restart under heavy use. Every start begins from the same clean data.
</details>

**Tests and checks**

```bash
cd backend && uv run pytest && uv run ruff check .
```

```bash
cd frontend && npm test && npm run build
```

## Architecture

```mermaid
flowchart LR
  subgraph batch [Pipeline, run once or on a schedule]
    D[Open data] --> S[Simulated shoppers]
    S --> F[Forecasting] --> R[Stock risk] --> W[Weekly flyer] --> O[Offers]
    S --> G[Segmentation] --> O
    F --> P[Planner demand, 12 weeks]
  end
  batch --> DB[(SQLite or PostgreSQL)]
  DB --> API[FastAPI]
  API --> UI[React app]
```

Code is organised by **feature** first, then by **layer**; a test reads every import and fails the build if a layer breaks the rule.

| Layer | Contains | May import |
|---|---|---|
| `domain/` | Business rules as pure functions and dataclasses | Standard library, numpy, pandas |
| `application/` | Use cases and ports (interfaces) | `domain` |
| `infrastructure/` | SQL, scikit-learn models, files, HTTP clients | `domain`, `application` |
| `api/` | FastAPI routers and schemas | `application` |

<details>
<summary><b>Folder map and what this buys</b></summary>

```
backend/grocery/
  shared/                 config, database plumbing, error types, reports
  features/
    catalog/              real stores and products from open data, branch plan
    sales/                receipts and weekly sales (simulated shoppers)
    forecasting/          features, model, backtest, stock risk, what-if
    flyer/                weekly flyer: discount ladder, selection rules, branch orders
    planner/              next 12 flyers: retail calendar, planning rules, promotion review
    experiments/          A/B test size, power and simulation
    segmentation/         customer behaviour, clustering, segment names
    offers/               affinity, propensity model, offer rules, personal flyer order
    branches/ customers/ overview/      read-only views
    warehouse/            analysis tables, SQL sandbox, upload, export
    outlook/              forecasting models, backtest, quarterly review
    lab/                  18 statistical and business analyses
    kpis/ analyst/ briefing/            targets, question answering, PDF report
  pipeline/run.py         composition root of the batch job
  api/app.py              composition root of the web API
frontend/src/
  app/                    shell and routes
  features/<name>/        that feature's API types, hooks, components and page
    journey/              the six steps, page guides, home page
    workbench/            CSV analysis: domain/ is pure and tested, ui/ draws it
    cases/ concepts/      case studies, simulators
  shared/                 HTTP client, UI pieces, formatting, glossary
    lib/stats/            tests, intervals and regression, no dependencies
frontend/tests/           the statistics against SciPy and statsmodels
```

- **Swap the data source.** A class reading real receipts replaces the simulation in one line.
- **Swap the model.** Use cases depend on ports, not on scikit-learn.
- **Test rules without a database.** Selection, planning, offer, stock and statistics rules are pure functions.
- **Business code does not know about HTTP.** Only `api/app.py` turns errors into status codes.
</details>

<details>
<summary><b>How each part works</b></summary>

**Forecast.** One row = "at the end of week *t*, how many units will this store sell of this product in week *t+h*?". One global `HistGradientBoostingRegressor`; Poisson loss for the point forecast, quantile loss for the range; time-based split.

**Weekly flyer.** Predicts every store and product with no promotion and with 15, 20 and 25% off (only levels it was trained on). Skips recently promoted products and likely stock-outs, keeps prices at least 5% above cost, takes the best 12 with at most 3 per category, and labels any traffic builders.

**Flyer planner.** Predicts 1 to 12 weeks ahead. Weeks are drafted in order: pins, then calendar promotions, then the best-scoring products that pass the rules. Event demand boosts and the share of sales taken from other products or later weeks are **assumptions**, shown and adjustable.

**A/B experiments.** Sample size and power for two shares, and a simulation of thousands of experiments with a known truth, including what repeated checking does.

**Segmentation.** 16 behaviour measures per customer, standardised, k-means for k = 3…8, best silhouette wins.

**Offers.** Cross-sell (ranked by a learned propensity model with 15 features, trained on earlier windows), lapsed favourites and win-back. Never below cost + 5%.

**Branch analysis.** Revenue and trend, mix indices against the network, stock alerts, written findings from plain rules.
</details>

## Limitations and next steps

- **Receipts are simulated.** Next: run on dunnhumby "The Complete Journey", which has real household receipts.
- **The flyer barely adds margin,** and the demand model learned "promotion or not" much better than "how deep".
- **The planner rests on assumptions where the data is silent.** Event boosts may count a December effect twice; cannibalisation (15%) and pull-forward (10%) cannot be measured here.
- **The planner only knows today's stock** and drafts weeks one after another.
- **A/B experiments are simulated.** No real shoppers are assigned to groups.
- **35 of 53 prices are estimates,** and volunteer-entered product data has gaps.
- **Prediction range is too narrow** (74.5% against 80%). Next: conformal calibration.
- **No login.** On a normal copy anyone who can reach the API can upload, delete, publish and edit, so put it on the internet only in public demo mode (`PUBLIC_DEMO=true`), which refuses every change.
- **Pipeline is run by hand.** Next: a weekly job and model versioning.
- **The Docker build has not been re-tested** since the latest features were added.

A step-by-step record of how this was built is in [`docs/build-journal.html`](docs/build-journal.html).

## Credits and licences

- Branches © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Products and prices from [Open Food Facts](https://world.openfoodfacts.org) and Open Prices (ODbL). Details: [`backend/open_data/README.md`](backend/open_data/README.md).
- Product photos (52 of 53) by Open Food Facts contributors, CC BY-SA 3.0: [`CREDITS.md`](frontend/public/products/CREDITS.md). No image, text or logo is copied from ah.nl.
- "Albert Heijn" is a trademark of its owner and is used here only to say which public data the study is about.
