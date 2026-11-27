"""Nearest-neighbour ranking by cosine similarity."""

import numpy as np


def normalise(vectors: np.ndarray) -> np.ndarray:
    """Scale every row to length 1, so a dot product equals the cosine similarity."""
    vectors = np.atleast_2d(np.asarray(vectors, dtype=np.float32))
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors / np.where(norms == 0, 1.0, norms)


def top_k(query: np.ndarray, matrix: np.ndarray, k: int) -> list[tuple[int, float]]:
    """The k rows of ``matrix`` most similar to ``query``, best first, as (row, score)."""
    if len(matrix) == 0:
        return []
    scores = normalise(matrix) @ normalise(query)[0]
    order = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in order]
