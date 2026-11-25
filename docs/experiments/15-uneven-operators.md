# 15: Are the error rates right for the set we have?

Status: rules and predictions below written Nov 25, before the simulation was written or run.

**Question.** The analysis was checked on 104 plans split evenly over four operators (08). We now have 95, split 16, 36, 19 and 24, and a strict set of 50 (10, 11, 12, 17), with operators weighted equally. Do the intervals and tests still do what they claim?

**What is simulated.** Made-up plans with a known truth, through the functions the real analysis uses, as in 08. Two things from the dev runs are added, because 08's guesses were kinder:
- **Runs of a plan barely differ** (10: 1 of 32 cells). So most of the variation is between plans (0.97 instead of 0.8), which makes the H1 differences sparse.
- **A condition can move plans in both directions.** The board's plan difficulty agrees with L0's at 0.9 instead of exactly, so a null means no change on average and not no change in any plan.

| Null scenario for H1 (true change 0) | |
|---|---|
| N1 | As in 08: catch 0.30, alarms 0.10, spread 0.8, plans unchanged |
| N2 | N1 with spread 0.97 |
| N3 | N2 with plans moving (0.9) |
| N4 | N3 with catch 0.55 and alarms 0.02, close to dev |
| N5 | N4 with operators that differ in difficulty (catch 0.25, 0.45, 0.65, 0.85) |
| N6 | N5 where the board helps the smallest operator by 0.15 and hurts the others by 0.05, which averages to zero |

2,000 repetitions, 2,000 draws, seed 11768. A rate near 5% has a standard error of about 0.5 points.

**Rules fixed now.**

| Set | Passes if |
|---|---|
| Main (95) | In every null scenario, p < 0.05 at most 7.0% of the time and the 95% interval holds the truth at least 92.5%. And with H1 and H2 both false, at least one wrongly supported at most 4.0% (N3 and N4) |
| Strict (50) | The same bars. If it fails, the strict set is reported as estimates with intervals and no verdict |

- **If main passes,** the rules of 08 stand, the "too few plans" warning is set to fire below 90 instead of 100, and the report quotes these rates.
- **If main fails in any scenario,** support for a hypothesis also needs a sign-flip permutation test within operators (plan differences, 10,000 flips) to give p < 0.05 after Holm, and the simulation is run again with it. No other fix is tried. If that fails too, H1 and H2 are
  reported as estimates with no verdict.
- Nothing here uses any reply from Qwen except what 09, 10 and 13 already reported about dev.

**Power is reported, not judged.** For a true net gain of 0.05, 0.10, 0.15 and 0.20 on the main set under N4's settings.

**Predictions.** Main: 5% to 7% in N1 to N4, up to 8% in N5 or N6. Strict: 6% to 9%. Wrongly supported family: 3% to 4% for main. Power at 0.10: 60% to 90%.

## What happened (Nov 25, 02:09 to 02:22)

Simulated with `analysis/check_uneven.py` (`check_uneven.txt` for the bootstrap alone, `check_uneven_flip.txt` with the sign-flip test added, a separate set of random numbers).

| Main set (95) | Bar | First run | With sign flip |
|---|---|---|---|
| p < 0.05 with no true change, worst of N1 to N6 | at most 7.0% | 6.5% | 7.3% bootstrap alone, 5.7% sign flip |
| 95% interval holds the truth, worst | at least 92.5% | 93.4% | 92.5% (bootstrap interval, N4) |
| At least one hypothesis wrongly supported, N3 and N4 | at most 4.0% | **4.2%**, 3.1% | 2.8%, 2.1% (both tests) |

- **First run: main misses one bar** (4.2% against 4.0%, with a standard error of about 0.45). The other bars hold. By the rule fixed beforehand that is a miss, so the fallback was run and not argued with.
- **With the fallback, main passes.** Requiring both the bootstrap and the sign flip, at least one hypothesis is wrongly supported 2.8% and 2.1% of the time. The interval's coverage sits at the bar in one scenario (92.5%, N4). The two independent runs gave 94.0% and 92.5% there, so
  we take it as about 93%. **So our "95%" intervals hold the truth about 93% of the time, and the report will say so.** The sign-flip test alone is at or below 5.7%.
- **Strict (50) fails** the bars it had (up to 8.0% to 9.4% of nulls at p < 0.05, coverage down to 90.3%). As fixed, it is reported as estimates with intervals and no verdict.
- **104 even** for reference: 4.9% to 6.5% bootstrap alone, 3.0% to 3.3% wrongly supported. So uneven operators cost about a point.
- **Power** for the main set at N4: net gain 0.05, 26.5% (both tests); 0.10, 76.5%; 0.15, 97.8%; 0.20, 100%. Requiring the second test costs at most 3 points.

## Predictions, scored

| Prediction | Result |
|---|---|
| Main 5% to 7% in N1 to N4, up to 8% in N5 or N6 | Nearly: 5.3% to 7.3%, with N4 at 7.3% in one of the two runs |
| Strict 6% to 9% | Nearly: 6.4% to 9.4% |
| Wrongly supported 3% to 4% for main | One of two was 4.2% |
| Power at 0.10: 60% to 90% | 79% (77% with both tests) |

## What changes

- **Support now needs both tests** (Holm-corrected within H1 and H2 for each), in `stats.sign_flip_p` and `analyze.hypotheses`. 432 tests pass.
- A strict-set analysis (`analyze --only main-strict`) prints estimates and no verdict.
- The "too few plans" warning fires below 90 (95 is simulated).
- Report: a net gain below about 0.10 is likely to be missed (27% power at 0.05, 77% at 0.10), and the 95% intervals should be read as about 93%.

## What we conclude, and what we can't

The tests are usable on the 95 plans, and slightly stricter than first planned. The simulation is of made-up plans with guessed difficulty and a few assumptions about how a condition moves plans. It can't show the real data behaves like it. The sign-flip test
assumes that with no effect a plan's difference is equally likely either way, which fits our measure.
