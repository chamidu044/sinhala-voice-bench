import numpy as np
import pytest

from svbench.metrics.stats import bootstrap_ci, percentile


def test_percentile_matches_numpy():
    xs = [5, 1, 9, 3, 7, 2]
    for q in (0, 25, 50, 90, 95, 100):
        assert percentile(xs, q) == pytest.approx(np.percentile(xs, q))


def test_bootstrap_is_deterministic_and_contains_the_mean():
    xs = list(range(100))
    lo, hi = bootstrap_ci(xs, lambda s: sum(s) / len(s))
    assert lo < 49.5 < hi
    assert (lo, hi) == bootstrap_ci(xs, lambda s: sum(s) / len(s))
