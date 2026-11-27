"""Turn cluster labels into the segment table shown to the business."""

import numpy as np
import pandas as pd

from grocery.features.segmentation.domain.naming import name_clusters

PROFILE_MEASURES = ["visits_per_week", "avg_basket_value", "avg_items", "weekly_spend",
                    "promo_share", "premium_share", "weekend_share"]  # fmt: skip


def build_segments(
    behaviour: pd.DataFrame, columns: list[str], labels: np.ndarray, centers: np.ndarray
) -> tuple[pd.DataFrame, pd.Series]:
    """Return (segment table, segment id per customer).

    Segments are numbered from largest (1) to smallest so ids are stable and readable.
    """
    order = np.argsort(-np.bincount(labels))
    new_id = {old: new + 1 for new, old in enumerate(order)}
    names = name_clusters(centers, columns)
    segment_id = pd.Series([new_id[label] for label in labels], index=behaviour.index)

    category_cols = [c for c in columns if c.startswith("cat_")]
    overall = behaviour[category_cols].mean()
    rows = []
    for old, new in new_id.items():
        members = behaviour[segment_id == new]
        name, description = names[old]
        share = members[category_cols].mean()
        index = (share / overall * 100).round(0)  # 100 = same as the average customer
        rows.append(
            {
                "id": new,
                "name": name,
                "description": f"Customers who {description}.",
                "size": int(len(members)),
                "share": float(len(members) / len(behaviour)),
                "profile": {
                    **{m: float(members[m].mean()) for m in PROFILE_MEASURES},
                    "category_share": {c[4:]: float(v) for c, v in share.items()},
                    "category_index": {c[4:]: float(v) for c, v in index.items()},
                },
            }
        )
    return pd.DataFrame(rows).sort_values("id").reset_index(drop=True), segment_id
