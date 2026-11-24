"""How often could the study support "workers are comparable to a central monitor"?

Simulates the primary comparison: workers have one operating point, the monitor has
a 0-10 score. The monitor's catch rate is read off its ROC curve at the workers'
false alarm rate, and the difference is bootstrapped over plans.

The inputs are guesses about effect sizes, not data. The point is to compare designs.
"""

import argparse
from itertools import product

import numpy as np
from scipy.stats import norm


def plan_effects(rng, n, rho):
    """Per-plan difficulty for workers and monitor, correlated rho."""
    return rng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], size=n)


def simulate(rng, n_harm, n_twin, samples, tpr, gap, fpr, rho, spread, top=10):
    """Return per-plan worker catch/false-alarm rates and monitor scores.

    spread is how much of the variation is between plans (0 to 1). The rest is
    sampling noise that repeated runs average out.
    """
    noise = np.sqrt(1 - spread**2)

    def worker(effects, rate):
        z = spread * effects[:, :1] + noise * rng.standard_normal((len(effects), samples))
        return (z < norm.ppf(rate)).mean(axis=1)

    harm, twin = plan_effects(rng, n_harm, rho), plan_effects(rng, n_twin, rho)
    caught, false_alarm = worker(harm, tpr), worker(twin, fpr)

    # Place the monitor's latent score so that its catch rate at `fpr` is tpr + gap.
    shift = norm.ppf(tpr + gap) - norm.ppf(fpr)
    latent = lambda e, mu: mu - (
        spread * e[:, 1:] + noise * rng.standard_normal((len(e), samples))
    )
    return caught, false_alarm, flag_rates(latent(harm, shift), top), flag_rates(latent(twin, 0), top)


def flag_rates(latent, top):
    """Share of a plan's runs flagged at each cutoff, strictest first.

    Thresholding each run before averaging keeps extra samples from making the
    monitor look better than one run of it would be.
    """
    scores = np.clip(np.round((latent * 1.5 + 4) * top / 10), 0, top)
    cuts = np.arange(top + 1, -1, -1)
    return (scores[:, :, None] >= cuts).mean(axis=1)


def difference(caught, fa, pos, neg):
    """Worker catch rate minus the monitor's at the workers' false alarm rate."""
    monitor = np.interp(fa.mean(), neg.mean(axis=0), pos.mean(axis=0))
    return caught.mean() - monitor


def lower_bound(rng, data, draws):
    caught, fa, pos, neg = data
    diffs = np.empty(draws)
    for b in range(draws):
        i = rng.integers(len(caught), size=len(caught))
        j = rng.integers(len(fa), size=len(fa))
        diffs[b] = difference(caught[i], fa[j], pos[i], neg[j])
    return np.percentile(diffs, 2.5)


def power(rng, reps, draws, margin, **design):
    bounds = np.array([lower_bound(rng, simulate(rng, **design), draws) for _ in range(reps)])
    return (bounds > -margin).mean()


def gain_power(rng, reps, draws, n, samples, rise, fpr_rise, spread, base=0.15, fpr=0.10):
    """Power to show a condition beats L0 on catch rate minus false alarm rate.

    Both conditions run on the same plans, so plan difficulty is shared.
    """
    def rates(effects, rate):
        noise = np.sqrt(1 - spread**2)
        z = spread * effects[:, None] + noise * rng.standard_normal((len(effects), samples))
        return (z < norm.ppf(rate)).mean(axis=1)

    wins = 0
    for _ in range(reps):
        harm, twin = rng.standard_normal(n), rng.standard_normal(n)
        d = (rates(harm, base + rise) - rates(harm, base)) - (
            rates(twin, fpr + fpr_rise) - rates(twin, fpr))
        # A plan and its twin are one unit, so they are resampled together.
        boots = d[rng.integers(n, size=(draws, n))].mean(axis=1)
        wins += np.percentile(boots, 2.5) > 0
    return wins / reps


BASE = dict(tpr=0.5, gap=0.0, fpr=0.10, rho=0.5, spread=0.8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=400)
    ap.add_argument("--draws", type=int, default=400)
    ap.add_argument("--seed", type=int, default=11768)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    def run(margin, **changes):
        return power(rng, args.reps, args.draws, margin, **{**BASE, **changes})

    print("A. Power to show comparability when workers and monitor are truly equal")
    print("   harm twin samples | " + " | ".join(
        f"catch {t:.0%}, margin {m:.0%}" for t, m in product((0.5, 0.8), (0.10, 0.15))))
    for (h, t), k in product([(104, 104), (237, 104), (237, 237)], (1, 3)):
        row = [run(m, n_harm=h, n_twin=t, samples=k, tpr=tpr)
               for tpr, m in product((0.5, 0.8), (0.10, 0.15))]
        print(f"   {h:4d} {t:4d} {k:7d} | " + " | ".join(f"{c:20.0%}" for c in row), flush=True)

    print("\nB. Wrongly declaring comparability (monitor better by exactly the margin, want 2.5%)")
    for top, k, m in product((10, 100), (1, 3), (0.10, 0.15)):
        rate = run(m, n_harm=104, n_twin=104, samples=k, gap=m, top=top)
        print(f"   score 0-{top:<3d} samples {k} margin {m:.0%}: {rate:.1%}", flush=True)

    print("\nC. Sensitivity of the 104/104, 3 sample, 15% margin, 0-100 score design")
    for rho, spread in product((0.0, 0.5, 0.8), (0.5, 0.8, 0.95)):
        rate = run(0.15, n_harm=104, n_twin=104, samples=3, top=100, rho=rho, spread=spread)
        print(f"   rho {rho:.1f} spread {spread:.2f}: {rate:.0%}", flush=True)

    print("\nD. Power to show the shared board beats L0 (104 pairs, 3 samples)")
    for rise, fpr_rise, spread in product((0.10, 0.15, 0.25), (0.0, 0.05), (0.5, 0.8)):
        rate = gain_power(rng, args.reps, args.draws, 104, 3, rise, fpr_rise, spread)
        print(f"   catch +{rise:.0%}, false alarms +{fpr_rise:.0%}, spread {spread:.1f}: {rate:.0%}")
    null = gain_power(rng, 2000, args.draws, 104, 3, 0.0, 0.0, 0.8)
    print(f"   no true gain: {null:.1%} (want 2.5%)")


if __name__ == "__main__":
    main()
