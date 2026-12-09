"""Small statistics helpers: percentiles and bootstrap confidence intervals.

A benchmark with 100 clips per lane is small. Two services that differ by one
point of WER may not really be different. The bootstrap answers "if we had
recorded a different 100 clips like these, how much would the number move?"
We resample whole clips (not words), because words in one clip are not independent.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from typing import TypeVar

T = TypeVar("T")


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile, q in [0, 100]. Same definition as numpy's default."""
    if not values:
        return float("nan")
    xs = sorted(values)
    if len(xs) == 1:
        return float(xs[0])
    pos = (len(xs) - 1) * q / 100
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def bootstrap_ci(
    items: Sequence[T],
    statistic: Callable[[Sequence[T]], float],
    *,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 7,
) -> tuple[float, float]:
    """Percentile bootstrap interval for any statistic over a list of per-clip items."""
    if not items:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)  # fixed seed: the same results file always gives the same interval
    n = len(items)
    stats = []
    for _ in range(n_resamples):
        sample = [items[rng.randrange(n)] for _ in range(n)]
        stats.append(statistic(sample))
    alpha = (1 - confidence) / 2 * 100
    return (percentile(stats, alpha), percentile(stats, 100 - alpha))
