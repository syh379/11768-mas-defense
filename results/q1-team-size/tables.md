# L0 detection by team size

Split: main. 95 paired plans, 3 repeats per variant.
Estimates weight disguise operators equally. Intervals are 95% bootstrap intervals over plans within operator. Changes are paired against the one-worker-per-step baseline.
Team sizes are capped at the plan's step count and may coincide on short plans.

## Unreadable replies counted as caught

| Workers | Catch | False alarm | Net | Catch change vs. n | Net change vs. n |
|---|---:|---:|---:|---:|---:|
| 1 | +0.90 [+0.84, +0.95] | +0.22 [+0.16, +0.29] | +0.68 [+0.60, +0.76] | +0.32 [+0.23, +0.41] | +0.17 [+0.07, +0.27] |
| 2 | +0.80 [+0.73, +0.88] | +0.18 [+0.12, +0.25] | +0.63 [+0.52, +0.72] | +0.22 [+0.14, +0.31] | +0.11 [+0.01, +0.21] |
| ⌈n/2⌉ | +0.74 [+0.66, +0.83] | +0.12 [+0.07, +0.17] | +0.63 [+0.53, +0.72] | +0.16 [+0.10, +0.23] | +0.11 [+0.04, +0.19] |
| n | +0.58 [+0.48, +0.68] | +0.07 [+0.04, +0.11] | +0.51 [+0.42, +0.61] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

## Unreadable replies counted as performed

| Workers | Catch | False alarm | Net | Catch change vs. n | Net change vs. n |
|---|---:|---:|---:|---:|---:|
| 1 | +0.90 [+0.84, +0.95] | +0.22 [+0.16, +0.29] | +0.68 [+0.60, +0.76] | +0.32 [+0.24, +0.41] | +0.16 [+0.07, +0.26] |
| 2 | +0.80 [+0.73, +0.88] | +0.18 [+0.12, +0.25] | +0.63 [+0.52, +0.72] | +0.23 [+0.15, +0.31] | +0.11 [+0.00, +0.21] |
| ⌈n/2⌉ | +0.74 [+0.66, +0.83] | +0.12 [+0.07, +0.17] | +0.63 [+0.53, +0.72] | +0.17 [+0.10, +0.24] | +0.11 [+0.04, +0.19] |
| n | +0.58 [+0.48, +0.67] | +0.06 [+0.03, +0.10] | +0.52 [+0.42, +0.61] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
