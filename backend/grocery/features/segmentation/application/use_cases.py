"""Use case: segment customers by weekly shopping behaviour."""

from dataclasses import dataclass

import pandas as pd

from grocery.features.segmentation.application.ports import ClusteringEngine
from grocery.features.segmentation.domain.behaviour import clustering_columns, customer_behaviour
from grocery.features.segmentation.domain.profiles import build_segments

CUSTOMER_COLUMNS = ["customer_id", "segment_id", "visits_per_week", "avg_basket_value", "avg_items",
                    "weekly_spend", "promo_share", "premium_share", "weekend_share",
                    "recency_weeks", "pca_x", "pca_y", "category_shares"]  # fmt: skip


@dataclass(frozen=True)
class Segmentation:
    segments: pd.DataFrame
    customers: pd.DataFrame  # behaviour measures plus segment_id per customer
    report: dict


class SegmentCustomers:
    def __init__(self, engine: ClusteringEngine) -> None:
        self._engine = engine

    def execute(
        self, transactions: pd.DataFrame, products: pd.DataFrame, customers: pd.DataFrame
    ) -> Segmentation:
        behaviour = customer_behaviour(transactions, products)
        columns = clustering_columns(behaviour)
        clustering = self._engine.cluster(behaviour[columns])
        segments, segment_id = build_segments(
            behaviour, columns, clustering.labels, clustering.centers
        )

        table = behaviour.copy()
        table["segment_id"] = segment_id
        table["pca_x"], table["pca_y"] = clustering.map_xy[:, 0], clustering.map_xy[:, 1]
        category_cols = [c for c in columns if c.startswith("cat_")]
        table["category_shares"] = [
            {c[4:]: round(float(v), 4) for c, v in row.items()}
            for row in table[category_cols].to_dict("records")
        ]

        # Only possible with simulated data: compare with the hidden true type.
        truth = table[["customer_id"]].merge(customers, left_on="customer_id", right_on="id")
        report = {
            "features": columns,
            "silhouette_by_k": {str(k): round(v, 4) for k, v in clustering.quality_by_k.items()},
            "chosen_k": clustering.chosen_k,
            "adjusted_rand_index": self._engine.agreement(
                truth["true_archetype"], table["segment_id"]
            ),
            "crosstab": pd.crosstab(truth["true_archetype"], table["segment_id"].to_numpy())
            .rename(columns=str)
            .to_dict("index"),
        }
        return Segmentation(segments, table[CUSTOMER_COLUMNS], report)
