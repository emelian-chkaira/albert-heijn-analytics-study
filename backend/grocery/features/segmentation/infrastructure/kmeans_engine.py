"""Adapter: clustering with scikit-learn (k-means, silhouette, PCA)."""

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from grocery.features.segmentation.application.ports import Clustering


class KMeansEngine:
    def __init__(self, k_range: range = range(3, 9), seed: int = 0) -> None:
        self._k_range = k_range
        self._seed = seed

    def cluster(self, measures: pd.DataFrame) -> Clustering:
        # Put every measure on the same scale: mean 0, standard deviation 1.
        X = StandardScaler().fit_transform(measures)
        # Try several numbers of clusters and keep the best-separated result.
        fitted = {
            k: KMeans(n_clusters=k, n_init=10, random_state=self._seed).fit(X)
            for k in self._k_range
        }
        quality = {k: float(silhouette_score(X, model.labels_)) for k, model in fitted.items()}
        best = max(quality, key=quality.get)
        return Clustering(
            labels=fitted[best].labels_,
            centers=fitted[best].cluster_centers_,
            quality_by_k=quality,
            chosen_k=int(best),
            map_xy=PCA(n_components=2, random_state=self._seed).fit_transform(X),
        )

    def agreement(self, truth: pd.Series, labels: pd.Series) -> float:
        """Adjusted Rand index: 0 = random grouping, 1 = identical grouping."""
        return float(adjusted_rand_score(truth, labels))
