"""Regression, classification and clustering."""

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.cluster import KMeans
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import confusion_matrix, roc_auc_score, silhouette_score
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import jarque_bera

from grocery.features.lab.domain.registry import Param, analysis
from grocery.features.lab.infrastructure.suite.sampling import design_matrix, load
from grocery.features.warehouse.domain.datasets import LEAKS
from grocery.features.warehouse.infrastructure.duck import Warehouse
from grocery.shared.artifacts import chart, heatmap, result, table
from grocery.shared.errors import InvalidRequestError

PREDICTORS = Param("predictor_columns", "Predictors", type="columns")
YES = ("yes", "true", "1", "1.0", "y")
NO = ("no", "false", "0", "0.0", "n")


def _check(db: Warehouse, target: str, predictors: list[str]) -> None:
    if target in predictors:
        raise InvalidRequestError("The outcome cannot also be a predictor")
    leaks = set(predictors) & set(LEAKS.get((db.key, target), ()))
    if leaks:
        raise InvalidRequestError(
            f"{', '.join(leaks)} already contains information about '{target}'. Remove it."
        )


@analysis(
    title="Linear regression", category="Predictive modelling", dataset="customers",
    description="Explain a numeric outcome: coefficients, significance, fit and assumptions.",
    params=(Param("target_column", "Outcome", kind="number", hint="total_spend|revenue|units"),
            PREDICTORS),
    example={"target_column": "total_spend",
             "predictor_columns": ["visits_per_week", "avg_items", "premium_share",
                                   "promo_share", "tenure_days", "catchment"]},
)
def linear_regression(db: Warehouse, target_column: str, predictor_columns: list[str]) -> dict:
    db.column(target_column, "number")
    _check(db, target_column, predictor_columns)
    frame, notes = load(db, [target_column, *predictor_columns])
    x = design_matrix(db, frame, predictor_columns)
    y = frame[target_column].astype(float)
    if y.std() == 0:
        raise InvalidRequestError("The outcome does not vary")
    if len(y) < x.shape[1] + 20:
        raise InvalidRequestError("Too many predictors for this number of rows")
    design = sm.add_constant(x, has_constant="add")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # HC3 standard errors stay valid when the error variance is not constant.
        fit = sm.OLS(y, design).fit(cov_type="HC3")
        intervals = fit.conf_int()
        vif = [variance_inflation_factor(design.to_numpy(), i) if x.shape[1] > 1 else 1.0
               for i in range(1, design.shape[1])]
        breusch = float(het_breuschpagan(fit.resid, design)[1])
        normality = float(jarque_bera(fit.resid)[1])
        cv = cross_val_score(LinearRegression(), x, y, scoring="neg_root_mean_squared_error",
                             cv=KFold(5, shuffle=True, random_state=0))
    coefficients = pd.DataFrame({
        "term": design.columns, "coefficient": fit.params.values,
        "robust_std_error": fit.bse.values, "p_value": fit.pvalues.values,
        "ci_low_95": intervals[0].values, "ci_high_95": intervals[1].values,
        "vif": [None, *vif],
    })
    diagnostics = pd.DataFrame({
        "measure": ["rows", "R squared", "adjusted R squared", "cross-validated RMSE",
                    "outcome std deviation", "Breusch-Pagan p (constant variance)",
                    "Jarque-Bera p (normal residuals)"],
        "value": [len(y), fit.rsquared, fit.rsquared_adj, float(-cv.mean()), float(y.std()),
                  breusch, normality],
    })
    significant = coefficients[(coefficients["term"] != "const") & (coefficients["p_value"] < 0.05)]
    summary = [
        f"The model explains {fit.rsquared * 100:.1f}% of the variation in {target_column} "
        f"(adjusted {fit.rsquared_adj * 100:.1f}%).",
        f"{len(significant)} of {x.shape[1]} terms are significant at 5%.",
    ]
    if any(v > 10 for v in vif):
        summary.append("Some VIF values exceed 10: predictors overlap, so single coefficients "
                       "are unstable.")
    if breusch < 0.05:
        summary.append("Error variance is not constant; robust standard errors are used.")
    summary += ["Coefficients describe association, not cause.", *notes]
    points = pd.DataFrame({"predicted": fit.fittedvalues, "residual": fit.resid})
    points = points.sample(min(len(points), 800), random_state=0).round(3)
    return result(
        summary,
        table("Coefficients", coefficients),
        table("Fit and diagnostics", diagnostics),
        chart("Residuals against predicted", "scatter", points, "predicted", ["residual"]),
    )


def _binary(values: pd.Series) -> np.ndarray:
    flags = values.astype(str).str.strip().str.lower()
    if set(flags.unique()) - set(YES) - set(NO):
        raise InvalidRequestError("The outcome must be a yes/no column")
    target = flags.isin(YES).to_numpy(int)
    if min(target.sum(), len(target) - target.sum()) < 10:
        raise InvalidRequestError("Need at least 10 'yes' and 10 'no' rows")
    return target


@analysis(
    title="Classification (churn prediction)", category="Predictive modelling",
    dataset="customers",
    description="Compare logistic regression, random forest and boosting on a yes/no outcome.",
    params=(Param("target_column", "Yes/no outcome", hint="lapsed|churn|response|on_promo"),
            PREDICTORS),
    example={"target_column": "lapsed",
             "predictor_columns": ["visits_per_week", "days_since_last_visit",
                                   "avg_basket_value", "spend_last_8_weeks",
                                   "spend_previous_8_weeks", "tenure_days", "promo_share",
                                   "distinct_products"]},
)
def classification(db: Warehouse, target_column: str, predictor_columns: list[str]) -> dict:
    _check(db, target_column, predictor_columns)
    frame, notes = load(db, [target_column, *predictor_columns], limit=20_000)
    y = _binary(frame[target_column])
    x = design_matrix(db, frame, predictor_columns)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, stratify=y, random_state=0
    )
    models = {
        "logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "random forest": RandomForestClassifier(
            n_estimators=150, min_samples_leaf=5, random_state=0
        ),
        "gradient boosting": HistGradientBoostingClassifier(
            max_depth=3, learning_rate=0.05, random_state=0
        ),
    }
    folds = StratifiedKFold(
        min(5, int(min(y_train.sum(), len(y_train) - y_train.sum()))), shuffle=True, random_state=0
    )
    scores = {n: cross_val_score(m, x_train, y_train, cv=folds, scoring="roc_auc")
              for n, m in models.items()}
    best = max(scores, key=lambda n: scores[n].mean())
    fitted = models[best].fit(x_train, y_train)
    probability = fitted.predict_proba(x_test)[:, 1]
    auc = float(roc_auc_score(y_test, probability))
    # With a rare outcome a 0.5 cut-off would almost never say "yes"; use the base rate.
    threshold = float(y_train.mean())
    matrix = confusion_matrix(y_test, probability >= threshold, labels=[0, 1])
    tn, fp, fn, tp = matrix.ravel()
    importance = permutation_importance(
        fitted, x_test, y_test, scoring="roc_auc", n_repeats=5, random_state=0
    )
    drivers = (
        pd.DataFrame({"feature": x.columns, "auc_drop": importance.importances_mean.round(4)})
        .sort_values("auc_drop", ascending=False).head(15).reset_index(drop=True)
    )
    leaderboard = pd.DataFrame(
        [{"model": n, "cv_roc_auc": s.mean(), "std": s.std()} for n, s in scores.items()]
    ).sort_values("cv_roc_auc", ascending=False).round(4)
    measures = pd.DataFrame({
        "measure": ["test ROC AUC", "accuracy", "precision", "recall", "base rate", "threshold"],
        "value": [auc, (tp + tn) / matrix.sum(), tp / (tp + fp) if tp + fp else 0,
                  tp / (tp + fn) if tp + fn else 0, float(y.mean()), threshold],
    })
    confusion = pd.DataFrame(
        {"actual": ["no", "yes"], "predicted_no": [tn, fn], "predicted_yes": [fp, tp]}
    )
    quality = ("little better than guessing" if auc < 0.6 else "weak" if auc < 0.7
               else "useful" if auc < 0.85 else "very strong")
    summary = [f"Best model: {best}, test ROC AUC {auc:.3f} ({quality})."]
    if tp + fp:
        summary.append(
            f"Of the rows it flags, {tp / (tp + fp) * 100:.0f}% really are 'yes' "
            f"(against {y.mean() * 100:.1f}% of all rows)."
        )
    if auc > 0.97:
        summary.append("This is suspiciously high: check that no predictor reveals the outcome.")
    summary += notes
    return result(
        summary,
        table("Model comparison", leaderboard),
        table("Test-set measures", measures),
        table("Confusion matrix", confusion),
        chart("Most important features", "bar", drivers, "feature", ["auc_drop"]),
        table("Feature importance", drivers),
    )


@analysis(
    title="K-means clustering", category="Predictive modelling", dataset="customers",
    description="Find natural groups; the number of clusters is chosen by silhouette score.",
    params=(Param("feature_columns", "Features", type="columns", kind="number"),),
    example={"feature_columns": ["visits_per_week", "avg_basket_value", "promo_share",
                                 "premium_share", "plant_based_share"]},
)
def clustering(db: Warehouse, feature_columns: list[str]) -> dict:
    for name in feature_columns:
        db.column(name, "number")
    if len(feature_columns) < 2:
        raise InvalidRequestError("Choose at least two features")
    frame, notes = load(db, feature_columns, limit=10_000)
    scaled = StandardScaler().fit_transform(frame[feature_columns].astype(float))
    distinct = len(np.unique(scaled, axis=0))
    if distinct < 3:
        raise InvalidRequestError("The features have too few different values to cluster")
    candidates = {}
    for k in range(2, min(8, distinct - 1) + 1):
        model = KMeans(n_clusters=k, n_init=10, random_state=0).fit(scaled)
        score = silhouette_score(
            scaled, model.labels_, sample_size=min(3000, len(scaled)), random_state=0
        )
        candidates[k] = (float(score), model.labels_)
    best = max(candidates, key=lambda k: candidates[k][0])
    score, labels = candidates[best]
    frame = frame.assign(cluster=[f"Cluster {i + 1}" for i in labels])
    profile = frame.groupby("cluster")[feature_columns].mean().round(3)
    z = ((profile - frame[feature_columns].mean())
         / frame[feature_columns].std().replace(0, 1)).round(2)
    profile.insert(0, "size", frame.groupby("cluster").size())
    choice = pd.DataFrame({
        "clusters": list(candidates),
        "silhouette": [round(v[0], 4) for v in candidates.values()],
    })
    strength = "weak" if score < 0.25 else "moderate" if score < 0.5 else "clear"
    return result(
        [f"{best} clusters (silhouette {score:.2f}: {strength} separation).", *notes],
        heatmap("Cluster profile (standard deviations from average)", z),
        table("Cluster averages", profile.reset_index()),
        table("Choice of cluster count", choice),
    )
