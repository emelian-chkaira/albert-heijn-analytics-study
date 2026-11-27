"""Measure a search: for each question, is the right passage among the top results?

A question counts as answered when one of the returned chunks contains one of
the phrases written down for it. Phrases rather than chunk ids, so changing the
chunk size does not invalidate the question set.
"""

from collections.abc import Callable
from dataclasses import dataclass

CUTOFFS = (1, 3, 5)


@dataclass(frozen=True)
class Question:
    text: str
    expect: tuple[str, ...]   # any of these phrases must appear in a retrieved chunk


def first_hit_rank(texts: list[str], expect: tuple[str, ...]) -> int | None:
    """Position (1 = best) of the first chunk containing an expected phrase."""
    for rank, text in enumerate(texts, start=1):
        lowered = text.lower()
        if any(phrase.lower() in lowered for phrase in expect):
            return rank
    return None


def evaluate_search(
    questions: list[Question], search: Callable[[str, int], list[str]]
) -> dict:
    """``search(question, k)`` returns the texts of the k best chunks, best first."""
    ranks = [first_hit_rank(search(q.text, max(CUTOFFS)), q.expect) for q in questions]
    n = len(questions)
    report: dict = {"questions": n}
    for k in CUTOFFS:
        report[f"hit_at_{k}"] = sum(r is not None and r <= k for r in ranks) / n
    report["mrr"] = sum(1 / r for r in ranks if r) / n     # mean reciprocal rank
    report["missed"] = [q.text for q, r in zip(questions, ranks, strict=True) if r is None]
    return report
