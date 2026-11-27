"""Ports of the segmentation feature."""

from dataclasses import dataclass
from typing import Protocol

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Clustering:
    labels: np.ndarray  # cluster number per customer
    centers: np.ndarray  # cluster centres in standardised units
    quality_by_k: dict[int, float]  # silhouette score for every k that was tried
    chosen_k: int
    map_xy: np.ndarray  # 2-D position per customer for the segment map


class ClusteringEngine(Protocol):
    """Groups customers. The algorithm (k-means today) is an implementation detail."""

    def cluster(self, measures: pd.DataFrame) -> Clustering: ...
    def agreement(self, truth: pd.Series, labels: pd.Series) -> float: ...


class SegmentRepository(Protocol):
    def save(self, segments: pd.DataFrame, customers: pd.DataFrame) -> None: ...


class SegmentQueries(Protocol):
    def segments(self) -> list[dict]: ...
    def scatter(self, limit: int) -> list[dict]: ...
    def report(self) -> dict: ...
