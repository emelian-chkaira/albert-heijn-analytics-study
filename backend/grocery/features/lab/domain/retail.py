"""Retail mathematics: price elasticity, promotion effect and ABC/XYZ classes.

Pure numpy and pandas, so each calculation can be checked by hand in a test.
"""

import numpy as np
import pandas as pd


def elasticity(frame: pd.DataFrame, fixed: str = "unit") -> dict | None:
    """How many percent units change when the price changes by one percent.

    A log-log regression with one intercept per ``fixed`` group (a product in a
    branch), so a cheap product selling more than a dear one does not count: only
    price changes of the same product do. Weeks with zero sales are left out,
    which biases the estimate towards zero for slow sellers.
    """
    data = frame[(frame["units"] > 0) & (frame["price"] > 0)]
    if len(data) < 50:
        return None
    x, y = np.log(data["price"]), np.log(data["units"])
    group = data[fixed]
    x = x - x.groupby(group, observed=True).transform("mean")
    y = y - y.groupby(group, observed=True).transform("mean")
    spread = float((x**2).sum())
    if spread < 1e-9:  # the price never changed
        return None
    slope = float((x * y).sum() / spread)
    residual = y - slope * x
    freedom = len(data) - data[fixed].nunique() - 1
    if freedom <= 0:
        return None
    error = float(np.sqrt((residual**2).sum() / freedom / spread))
    return {
        "elasticity": round(slope, 3), "std_error": round(error, 3),
        "ci_low": round(slope - 1.96 * error, 3), "ci_high": round(slope + 1.96 * error, 3),
        "rows": int(len(data)),
    }


def promo_effect(frame: pd.DataFrame) -> pd.DataFrame:
    """Per product: an average promotion week against an average normal week.

    ``frame`` has product, on_promo, weeks, units, revenue and margin (weekly
    averages per branch).
    """
    wide = frame.pivot(index="product", columns="on_promo",
                       values=["units", "revenue", "margin", "weeks"])
    if (True not in wide["units"].columns) or (False not in wide["units"].columns):
        return pd.DataFrame()
    normal = {m: wide[(m, False)] for m in ("units", "revenue", "margin")}
    promo = {m: wide[(m, True)] for m in ("units", "revenue", "margin")}
    out = pd.DataFrame({
        "units_normal": normal["units"], "units_promo": promo["units"],
        "units_uplift_pct": (promo["units"] / normal["units"] - 1) * 100,
        "revenue_change_pct": (promo["revenue"] / normal["revenue"] - 1) * 100,
        "margin_change_per_week": promo["margin"] - normal["margin"],
        "promo_weeks": wide[("weeks", True)],
    })
    out = out.replace([np.inf, -np.inf], np.nan).dropna().round(2)
    return out.sort_values("margin_change_per_week", ascending=False).reset_index()


def abc_xyz(weekly: pd.DataFrame, x_limit: float = 0.25, y_limit: float = 0.35) -> pd.DataFrame:
    """ABC by revenue share, XYZ by how much weekly units vary (coefficient of variation).

    ``weekly`` has product, week, units and revenue (chain totals).
    """
    by = weekly.groupby("product", observed=True)
    out = by.agg(revenue=("revenue", "sum"), mean_units=("units", "mean"),
                 std_units=("units", "std"))
    out = out.sort_values("revenue", ascending=False)
    share = out["revenue"] / out["revenue"].sum()
    before = share.cumsum() - share
    out["abc"] = np.select([before < 0.8, before < 0.95], ["A", "B"], "C")
    out["variation"] = (out.pop("std_units") / out["mean_units"]).round(3)
    out["xyz"] = np.select(
        [out["variation"] <= x_limit, out["variation"] <= y_limit], ["X", "Y"], "Z"
    )
    out["revenue_share_pct"] = (share * 100).round(2)
    out["revenue"] = out["revenue"].round(2)
    out["mean_units"] = out["mean_units"].round(1)
    return out.reset_index()
