"""Statistics the plan requires (Section 5): paired t-test across seeds, bootstrap CI over test flows.

A comparison "passes" when the difference has the stated sign and the paired test gives p < 0.05,
with a bootstrap 95% CI over flows as a check. All numbers in the paper are 5-seed mean +- std.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from scipy import stats as st


def mean_std(values) -> tuple[float, float]:
    v = np.asarray(values, dtype=np.float64)
    return float(v.mean()), float(v.std(ddof=1)) if len(v) > 1 else 0.0


def paired_t_test(a, b) -> dict[str, float]:
    """Paired t-test over seeds (a_i - b_i). Returns mean difference, t, p (two-sided)."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    assert a.shape == b.shape and len(a) >= 2, "need the same seeds for both models"
    t, p = st.ttest_rel(a, b)
    return {"mean_diff": float((a - b).mean()), "t": float(t), "p": float(p), "n": int(len(a))}


def bootstrap_ci(metric: Callable[[np.ndarray], float], n: int, n_boot: int = 1000, alpha: float = 0.05,
                 seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap over flow indices: `metric(idx)` computes the statistic on a resample."""
    rng = np.random.default_rng(seed)
    vals = np.array([metric(rng.integers(0, n, n)) for _ in range(n_boot)])
    return float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))


def passes(a, b, expect_sign: int = +1, alpha: float = 0.05) -> bool:
    """The plan's pass rule: difference has the expected sign and the paired test rejects at alpha."""
    r = paired_t_test(a, b)
    return (np.sign(r["mean_diff"]) == expect_sign) and (r["p"] < alpha)
