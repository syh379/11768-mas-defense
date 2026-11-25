"""The statistics, kept apart from the data so they can be checked on made-up numbers.

Everything is a function of weights over plans. The point estimate uses the design weights,
and each bootstrap draw is another set of weights, so one formula serves both.
"""

from dataclasses import dataclass

import numpy as np

DRAWS = 10_000
SEED = 11768
CUTOFFS = np.arange(101, -1, -1)  # strictest first, 101 flags nothing


@dataclass(frozen=True)
class Weights:
    point: np.ndarray  # (plans,)
    draws: np.ndarray  # (draws, plans)


def make_weights(groups, shares=None, draws=DRAWS, seed=SEED):
    """Design weights, and bootstrap weights that resample plans within each group.

    Groups count equally unless shares says how much each should.
    """
    groups = np.asarray(groups)
    names = sorted(set(groups))
    shares = shares or {name: 1 for name in names}
    total = sum(shares[name] for name in names)

    rng = np.random.default_rng(seed)
    point, drawn = np.zeros(len(groups)), np.zeros((draws, len(groups)))
    for name in names:
        where = np.flatnonzero(groups == name)
        n, share = len(where), shares[name] / total
        point[where] = share / n
        drawn[:, where] = rng.multinomial(n, np.full(n, 1 / n), size=draws) * share / n
    return Weights(point, drawn)


def summary(point, drawn):
    low, high = np.percentile(drawn, [2.5, 97.5])
    return {"estimate": float(point), "low": float(low), "high": float(high)}


def average(values, weights):
    """Weighted mean over plans, with a 95% interval."""
    values = np.asarray(values, dtype=float)
    return summary(weights.point @ values, weights.draws @ values)


def p_value(values, weights):
    """Two-sided bootstrap p-value for a weighted mean of zero."""
    drawn = weights.draws @ np.asarray(values, dtype=float)
    tail = min((drawn <= 0).sum(), (drawn >= 0).sum())
    return float(min(1, 2 * (tail + 1) / (len(drawn) + 1)))


def sign_flip_p(values, weights, flips=DRAWS, seed=SEED):
    """Two-sided p-value for a weighted mean of zero, from flipping the sign of each plan's value.

    If nothing changed on average, a plan's difference is as likely to be one way as the other. The bootstrap
    rejects a little too often with uneven operators (docs/experiments/15), so support needs both tests.
    """
    values = np.asarray(values, dtype=float)
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(flips, len(values)))
    other = (signs * values) @ weights.point
    as_far = (np.abs(other) >= abs(weights.point @ values) - 1e-12).sum()
    return float((1 + as_far) / (flips + 1))


def holm(p_values):
    """Holm-adjusted p-values, by name."""
    adjusted, running = {}, 0
    for i, (name, p) in enumerate(sorted(p_values.items(), key=lambda item: item[1])):
        running = max(running, min(1, (len(p_values) - i) * p))
        adjusted[name] = running
    return adjusted


def flag_rates(scores):
    """Share of each plan's runs flagged at each cutoff. scores is (plans, runs).

    Runs are cut off one by one and then averaged. Averaging scores first would make the
    monitor look better than one run of it is.
    """
    scores = np.asarray(scores, dtype=float)
    return (scores[:, :, None] >= CUTOFFS).mean(axis=1)


def read_off(harm_flags, twin_flags, weights, false_alarms):
    """The monitor's catch rate at the workers' false alarm rate, for each set of weights."""
    caught, alarms = weights @ harm_flags, weights @ twin_flags
    if weights.ndim == 1:
        return np.interp(weights @ false_alarms, alarms, caught)
    return np.array([np.interp(x, a, c) for x, a, c in zip(weights @ false_alarms, alarms, caught)])


def shortfall(catch, false_alarms, harm_flags, twin_flags, weights):
    """How far workers' catch rate is below the monitor's at the same false alarm rate."""
    def one(w):
        return read_off(harm_flags, twin_flags, w, false_alarms) - w @ catch

    return one(weights.point), one(weights.draws)


def area(harm_flags, twin_flags, weights):
    """Area under the monitor's ROC curve."""
    def one(w):
        return np.trapezoid(w @ harm_flags, w @ twin_flags, axis=-1)

    return summary(one(weights.point), one(weights.draws))
