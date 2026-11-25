"""Do the tests and intervals hold for the plans we have, with uneven operators? Rules are in docs/experiments/15.

    python analysis/check_uneven.py > analysis/check_uneven.txt

Like check_stats.py, but plans come in operators of given sizes, runs of a plan barely differ, and the
board can move single plans while changing nothing on average.
"""

import argparse
from statistics import NormalDist

import numpy as np

from mas_defense.stats import average, holm, make_weights, p_value

Z = NormalDist().inv_cdf
SETS = {"even 104": (26, 26, 26, 26), "main 95": (16, 36, 19, 24), "strict 50": (10, 11, 12, 17)}  # smallest first, which N6 relies on
EVEN = (0, 0, 0, 0)

# name: catch rate per operator at L0, alarm rate, spread, how well the board's difficulty agrees with L0's, the
# board's change in catch per operator (equal weights: these average to the true change)
NULLS = {
    "N1": ((0.30,) * 4, 0.10, 0.80, 1.0, EVEN),
    "N2": ((0.30,) * 4, 0.10, 0.97, 1.0, EVEN),
    "N3": ((0.30,) * 4, 0.10, 0.97, 0.9, EVEN),
    "N4": ((0.55,) * 4, 0.02, 0.97, 0.9, EVEN),
    "N5": ((0.25, 0.45, 0.65, 0.85), 0.02, 0.97, 0.9, EVEN),
    "N6": ((0.25, 0.45, 0.65, 0.85), 0.02, 0.97, 0.9, (0.15, -0.05, -0.05, -0.05)),
}


def groups(sizes):
    return np.repeat(np.arange(len(sizes)), sizes)


def rates(rng, effects, cut, spread, runs):
    """Share of runs in which each plan is caught. cut holds each plan's threshold."""
    latent = spread * effects[:, None] + np.sqrt(1 - spread**2) * rng.standard_normal((len(effects), runs))
    return (latent < cut[:, None]).mean(axis=1)


def moved(rng, effects, agree):
    return agree * effects + np.sqrt(1 - agree**2) * rng.standard_normal(len(effects))


def one_h1(rng, sizes, catch, alarm, spread, agree, change, runs=3):
    g = groups(sizes)
    catch, change = np.asarray(catch, float), np.asarray(change, float)
    cut = lambda rate: np.array([Z(p) for p in np.clip(rate, 0.001, 0.999)])[g]
    harm, twin = rng.standard_normal(len(g)), rng.standard_normal(len(g))
    alarms = np.full(len(sizes), alarm)
    board_harm, board_twin = moved(rng, harm, agree), moved(rng, twin, agree)
    return (rates(rng, board_harm, cut(catch + change), spread, runs) - rates(rng, harm, cut(catch), spread, runs)
            - rates(rng, board_twin, cut(alarms), spread, runs) + rates(rng, twin, cut(alarms), spread, runs))


def sign_flip_p(values, sizes, rng, flips=10_000):
    """Two-sided. Under the null a plan's difference is as likely to be negative, so signs are flipped plan by plan
    and the operator-weighted mean compared with the one seen."""
    point = (values / np.repeat(sizes, sizes)).sum() / len(sizes)
    signs = rng.choice([-1.0, 1.0], size=(flips, len(values)))
    other = (signs * values / np.repeat(sizes, sizes)).sum(axis=1) / len(sizes)
    return float(np.mean(np.abs(other) >= abs(point) - 1e-12))


def check(rng, reps, draws, sizes, scenario, flip):
    catch, alarm, spread, agree, change = scenario
    truth = float(np.mean(change))
    g = groups(sizes)
    covered = rejected = flipped = 0
    for r in range(reps):
        values = one_h1(rng, sizes, catch, alarm, spread, agree, change)
        w = make_weights(g, draws=draws, seed=r)
        e = average(values, w)
        covered += e["low"] - 1e-12 <= truth <= e["high"] + 1e-12
        rejected += p_value(values, w) < 0.05
        if flip:
            flipped += sign_flip_p(values, sizes, rng, 2000) < 0.05
    return covered / reps, rejected / reps, flipped / reps


def family(rng, reps, draws, sizes, scenario, flip):
    """H1 and H2 both false: is at least one wrongly supported? Support needs a positive estimate."""
    catch, alarm, spread, agree, _ = scenario
    g, wrong, wrong_flip = groups(sizes), 0, 0
    for r in range(reps):
        w = make_weights(g, draws=draws, seed=r)
        values = {h: one_h1(rng, sizes, catch, alarm, spread, agree, EVEN) for h in ("H1", "H2")}
        adjusted = holm({k: p_value(v, w) for k, v in values.items()})
        hit = {k for k, v in values.items() if adjusted[k] < 0.05 and w.point @ v > 0}
        wrong += bool(hit)
        if flip:
            flips = holm({k: sign_flip_p(v, sizes, rng, 2000) for k, v in values.items()})
            wrong_flip += any(flips[k] < 0.05 for k in hit)
    return wrong / reps, wrong_flip / reps


def power(rng, reps, draws, sizes, gain, flip):
    """Share of repetitions with p < 0.05 and a positive estimate, by the bootstrap and by both tests."""
    catch, alarm, spread, agree, _ = NULLS["N4"]
    found = both = 0
    for r in range(reps):
        values = one_h1(rng, sizes, catch, alarm, spread, agree, (gain,) * 4)
        w = make_weights(groups(sizes), draws=draws, seed=r)
        hit = p_value(values, w) < 0.05 and w.point @ values > 0
        found += hit
        both += hit and flip and sign_flip_p(values, sizes, rng, 2000) < 0.05
    return found / reps, both / reps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=2000)
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=11768)
    ap.add_argument("--flip", action="store_true", help="also try the sign-flip test")
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    print(f"{args.reps} repetitions, {args.draws} draws, seed {args.seed}")
    for name, sizes in SETS.items():
        print(f"\n{name} {sizes}: H1 true change zero (N6: zero on average over operators)")
        for scenario, setting in NULLS.items():
            covered, rejected, flipped = check(rng, args.reps, args.draws, sizes, setting, args.flip)
            print(f"   {scenario}: interval holds the truth {covered:.1%}, p < 0.05 {rejected:.1%}"
                  + (f", sign-flip p < 0.05 {flipped:.1%}" if args.flip else ""), flush=True)
        for scenario in ("N3", "N4"):
            wrong, both = family(rng, args.reps, args.draws, sizes, NULLS[scenario], args.flip)
            print(f"   family, {scenario}: at least one wrongly supported {wrong:.1%}"
                  + (f", with sign-flip too {both:.1%}" if args.flip else ""), flush=True)
    print("\npower under N4, main 95:", flush=True)
    for gain in (0.05, 0.10, 0.15, 0.20):
        boot, both = power(rng, args.reps, args.draws, SETS["main 95"], gain, args.flip)
        print(f"   net gain {gain:.2f}: {boot:.1%}" + (f", both tests {both:.1%}" if args.flip else ""), flush=True)


if __name__ == "__main__":
    main()
