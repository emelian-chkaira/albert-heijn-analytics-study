"""Business rule: give each cluster a name a marketer would use."""

import numpy as np

# (measure, name if the cluster is unusually HIGH on it, plain description)
NAMING_RULES = [
    ("cat_Plant-based", "Plant-based shoppers", "spend far more on plant-based products"),
    ("cat_Ready meals", "Convenience shoppers", "make small trips for ready meals and snacks"),
    ("premium_share", "Premium foodies", "choose premium products and ignore promotions"),
    ("promo_share", "Deal hunters", "buy mostly on promotion and prefer value products"),
    ("cat_Produce", "Fresh & healthy", "spend most on fruit and vegetables"),
    ("cat_Breakfast", "Family stock-up shoppers", "fill big baskets with breakfast and staples"),
    ("log_basket_value", "Big weekly shoppers", "do one large shop per week"),
    ("cat_Meat & fish", "Meat & fish lovers", "spend more on meat and fish"),
    ("cat_Snacks", "Snack lovers", "spend more on snacks and drinks"),
    ("visits_per_week", "Frequent regulars", "visit more often than anyone else"),
    ("weekend_share", "Weekend shoppers", "shop mainly at the weekend"),
]


def name_clusters(centers: np.ndarray, columns: list[str]) -> dict[int, tuple[str, str]]:
    """Name each cluster after the measure where it stands out the most.

    ``centers`` are in standardised units: 1.5 means "1.5 standard deviations
    above the average customer". The strongest signals are assigned first and a
    name is never used twice.
    """
    candidates = []
    for measure, name, description in NAMING_RULES:
        if measure in columns:
            j = columns.index(measure)
            candidates += [(centers[k, j], k, name, description) for k in range(len(centers))]
    names: dict[int, tuple[str, str]] = {}
    used: set[str] = set()
    for strength, k, name, description in sorted(candidates, reverse=True):
        if k not in names and name not in used and strength > 0.3:
            names[k] = (name, description)
            used.add(name)
    for k in range(len(centers)):
        names.setdefault(k, (f"Mainstream shoppers {k + 1}", "shop close to the average"))
    return names
