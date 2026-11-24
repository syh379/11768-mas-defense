"""Do the analysis functions give the error rates and coverage they claim?

Made-up plans with a known truth go through the functions the real analysis uses. Plans differ
in difficulty, and a plan's runs share it. The sizes of the effects are guesses.
"""

import argparse
from statistics import NormalDist

import numpy as np

from mas_defense.stats import (average, flag_rates, holm, make_weights, p_value,
                               read_off, shortfall)

Z = NormalDist().inv_cdf
SPREAD = 0.8  # how much of the variation is between plans


def latent(rng, effects, runs, spread=SPREAD):
    return spread * effects[:, None] + np.sqrt(1 - spread**2) * rng.standard_normal((len(effects), runs))


def rates(rng, effects, rate, runs):
    return (latent(rng, effects, runs) < Z(rate)).mean(axis=1)


def one_h1(rng, n, runs, rise, alarm_rise, base=0.3, alarms=0.1):
    """H1 values. rise and alarm_rise are added to L0's rates by the board."""
    harm, twin = rng.standard_normal(n), rng.standard_normal(n)
    return (rates(rng, harm, base + rise, runs) - rates(rng, harm, base, runs)
            - rates(rng, twin, alarms + alarm_rise, runs) + rates(rng, twin, alarms, runs))


def groups(n):
    return np.arange(n) % 4


def bootstrap_weights(n, draws, seed):
    return make_weights(groups(n), draws=draws, seed=seed)


def check_h1(rng, reps, draws, n, runs, rise, alarm_rise, base=0.3, alarms=0.1):
    truth = rise - alarm_rise
    covered = rejected = 0
    for r in range(reps):
        values = one_h1(rng, n, runs, rise, alarm_rise, base, alarms)
        w = bootstrap_weights(n, draws, r)
        e = average(values, w)
        covered += e["low"] <= truth <= e["high"]
        rejected += p_value(values, w) < 0.05
    return covered / reps, rejected / reps


def check_family(rng, reps, draws, n, runs):
    """Two nulls at once: how often is at least one wrongly supported after Holm?"""
    wrong = 0
    for r in range(reps):
        w = bootstrap_weights(n, draws, r)
        values = {"H1": one_h1(rng, n, runs, 0, 0), "H2": one_h1(rng, n, runs, 0, 0, base=0.5)}
        adjusted = holm({k: p_value(v, w) for k, v in values.items()})
        wrong += any(adjusted[k] < 0.05 and w.point @ v > 0 for k, v in values.items())
    return wrong / reps


def monitor_flags(rng, effects, shift, runs, sign=1):
    score = np.clip(np.round(50 + 18 * (shift - sign * latent(rng, effects, runs))), 0, 100)
    return flag_rates(score)


def make_sides(rng, n, runs, catch, alarms, gap):
    """Workers with a known catch and alarm rate, and a monitor that catches gap more at that rate."""
    pair = rng.multivariate_normal([0, 0], [[1, 0.5], [0.5, 1]], size=(2, n))
    harm, twin = pair[0], pair[1]
    shift = Z(catch + gap) - Z(alarms)
    return (rates(rng, harm[:, 0], catch, runs), rates(rng, twin[:, 0], alarms, runs),
            monitor_flags(rng, harm[:, 1], shift, runs), monitor_flags(rng, twin[:, 1], 0, runs))


def check_shortfall(rng, reps, draws, n, runs, gap, catch=0.4, alarms=0.1):
    # The scores are rounded, so the truth is read off a very large sample.
    big = make_sides(np.random.default_rng(1), 200_000, 1, catch, alarms, gap)
    even = np.full(200_000, 1 / 200_000)
    truth = float(read_off(big[2], big[3], even, big[1]) - even @ big[0])
    covered, points, low_side = 0, [], 0
    for r in range(reps):
        c, a, h, t = make_sides(rng, n, runs, catch, alarms, gap)
        point, drawn = shortfall(c, a, h, t, bootstrap_weights(n, draws, r))
        low, high = np.percentile(drawn, [2.5, 97.5])
        covered += low <= truth <= high
        low_side += high < 0.15
        points.append(point)
    return truth, np.mean(points) - truth, covered / reps, low_side / reps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=11768)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    print("A. H1: coverage of the 95% interval, and share of p < 0.05")
    for n, runs, rise, alarm_rise in ((104, 3, 0, 0), (104, 3, 0.1, 0.1), (104, 3, 0.15, 0.05),
                                      (104, 3, 0.25, 0.0), (104, 1, 0, 0), (45, 3, 0, 0), (16, 3, 0, 0)):
        covered, rejected = check_h1(rng, args.reps, args.draws, n, runs, rise, alarm_rise)
        print(f"   {n:3d} plans, {runs} runs, catch +{rise:.2f}, alarms +{alarm_rise:.2f}: "
              f"covered {covered:.1%}, p < 0.05 {rejected:.1%}", flush=True)

    for base, alarms in ((0.05, 0.02), (0.95, 0.9)):
        covered, rejected = check_h1(rng, args.reps, args.draws, 104, 3, 0, 0, base, alarms)
        print(f"   104 plans, 3 runs, no change, catch {base:.2f}, alarms {alarms:.2f}: "
              f"covered {covered:.1%}, p < 0.05 {rejected:.1%}", flush=True)

    print("B. Both hypotheses false, Holm: at least one wrongly supported (want at most 2.5%, "
          "since support also needs a positive estimate)")
    for n in (104, 16):
        print(f"   {n:3d} plans: {check_family(rng, args.reps, args.draws, n, 3):.1%}", flush=True)

    reps, draws = max(args.reps // 4, 50), max(args.draws // 2, 200)
    print(f"C. Monitor shortfall ({reps} repetitions): truth, bias, coverage, "
          "share whose interval rules out 15 points")
    for n, gap in ((104, 0.0), (104, 0.15), (104, 0.3), (16, 0.15)):
        truth, bias, covered, ruled = check_shortfall(rng, reps, draws, n, 3, gap)
        print(f"   {n:3d} plans, gap {gap:.2f}: truth {truth:+.3f}, bias {bias:+.3f}, covered {covered:.1%}, "
              f"rules out 15 points {ruled:.1%}", flush=True)


if __name__ == "__main__":
    main()
