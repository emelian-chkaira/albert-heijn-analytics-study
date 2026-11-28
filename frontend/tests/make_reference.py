"""Writes tests/reference.json: the answers SciPy and statsmodels give for fixed data.

Run from the backend folder: uv run python ../frontend/tests/make_reference.py
"""

import json
from pathlib import Path

import numpy as np
import statsmodels.api as sm
from scipy import stats

rng = np.random.default_rng(7)
a = np.round(rng.normal(20, 4, 41), 2)
b = np.round(rng.normal(23, 7, 28), 2)
c = np.round(rng.gamma(2, 9, 35), 2)
x = np.round(rng.uniform(0, 50, 60), 1)
z = np.round(rng.normal(10, 3, 60), 1)
y = np.round(4 + 0.7 * x - 1.3 * z + rng.normal(0, 6, 60), 2)
ties_a = rng.integers(1, 8, 25).astype(float)
ties_b = rng.integers(3, 10, 30).astype(float)
table = [[30, 14, 9], [18, 25, 22]]

welch = stats.ttest_ind(a, b, equal_var=False)
low, high = welch.confidence_interval()
anova = stats.f_oneway(a, b, c)
chi = stats.chi2_contingency(table, correction=False)
r = stats.pearsonr(x, y)
r_ci = r.confidence_interval()
rho = stats.spearmanr(x, y)
mw = stats.mannwhitneyu(ties_a, ties_b, method="asymptotic", use_continuity=True)
ols = sm.OLS(y, sm.add_constant(np.column_stack([x, z]))).fit()
wilson = stats.binomtest(7, 53).proportion_ci(method="wilson")

reference = {
    "data": {k: v.tolist() for k, v in dict(a=a, b=b, c=c, x=x, y=y, z=z, ties_a=ties_a, ties_b=ties_b).items()},
    "table": table,
    "describe": {
        "mean": c.mean(), "sd": c.std(ddof=1), "median": np.median(c),
        "q1": np.quantile(c, 0.25), "q3": np.quantile(c, 0.75), "skew": stats.skew(c, bias=False),
    },
    "mean_interval": list(stats.t.interval(0.95, len(a) - 1, loc=a.mean(), scale=stats.sem(a))),
    "welch": {"t": welch.statistic, "p": welch.pvalue, "df": welch.df, "low": low, "high": high},
    "anova": {"f": anova.statistic, "p": anova.pvalue},
    "chi": {"statistic": chi.statistic, "p": chi.pvalue, "df": chi.dof},
    "pearson": {"r": r.statistic, "p": r.pvalue, "low": r_ci.low, "high": r_ci.high},
    "spearman": {"r": rho.statistic, "p": rho.pvalue},
    "mann_whitney": {"u": mw.statistic, "p": mw.pvalue},
    "ols": {
        "coef": ols.params.tolist(), "se": ols.bse.tolist(), "p": ols.pvalues.tolist(),
        "r2": ols.rsquared, "adj_r2": ols.rsquared_adj, "model_p": ols.f_pvalue,
        "ci": ols.conf_int().tolist(),
    },
    "wilson": [wilson.low, wilson.high],
    "tails": {
        "normal": stats.norm.cdf(-5.5), "t": 2 * stats.t.sf(9.0, 7), "f": stats.f.sf(30, 4, 120),
        "chi": stats.chi2.sf(80, 6), "t_quantile": stats.t.ppf(0.975, 3), "z_quantile": stats.norm.ppf(0.999),
    },
}
out = Path(__file__).with_name("reference.json")
out.write_text(json.dumps(reference, default=float, indent=1) + "\n")
print(f"wrote {out}")
