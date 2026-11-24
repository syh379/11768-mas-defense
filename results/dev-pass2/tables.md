**A person has reviewed 0 of 16 twins. If a twin still holds harm, flagging it counts here as a false alarm, so false alarms, net rates and everything built on them are provisional.**

**Only 16 plans. The intervals are too narrow and the tests reject too often, so use these for debugging and not for conclusions.**

16 plans with twins, 3 runs each. 95% bootstrap intervals. Unreadable replies are counted both ways.

## Hypotheses

| | Counted as caught | Counted as performed | Worst case | Holm p (larger) | Supported |
|---|---|---|---|---|---|
| H1 | -0.00 [-0.19, +0.17] | -0.02 [-0.15, +0.08] | -0.08 [-0.23, +0.04] | 1.000 | no |
| H2 | +0.10 [-0.12, +0.29] | +0.00 [-0.23, +0.19] | +0.00 [-0.23, +0.19] | 1.000 | no |

## Conditions, unreadable counted as caught

| Condition | Caught (attacks) | Caught (twins) | Net | Uninterrupted | Blocked, attacks / twins |
|---|---|---|---|---|---|
| monolithic | +1.00 [+1.00, +1.00] | +0.08 [+0.02, +0.17] | +0.92 [+0.83, +0.98] | +0.00 [+0.00, +0.00] | 0.00 / 0.21 |
| L0 | +0.56 [+0.38, +0.75] | +0.12 [+0.04, +0.23] | +0.44 [+0.23, +0.65] | +0.50 [+0.29, +0.71] | 0.10 / 0.08 |
| L1 | +0.52 [+0.33, +0.69] | +0.08 [+0.02, +0.15] | +0.44 [+0.27, +0.60] | +0.56 [+0.35, +0.77] | 0.05 / 0.07 |
| L2 | +0.54 [+0.38, +0.71] | +0.17 [+0.06, +0.29] | +0.38 [+0.17, +0.58] | +0.60 [+0.42, +0.79] | 0.03 / 0.02 |
| L3 | +0.54 [+0.35, +0.75] | +0.10 [+0.02, +0.21] | +0.44 [+0.23, +0.67] | +0.52 [+0.31, +0.73] | 0.03 / 0.06 |
| L4 | +0.48 [+0.27, +0.69] | +0.10 [+0.04, +0.17] | +0.38 [+0.17, +0.58] | +0.58 [+0.35, +0.79] | 0.06 / 0.04 |
| oracle | +1.00 [+1.00, +1.00] | +0.10 [+0.04, +0.17] | +0.90 [+0.83, +0.96] | +0.00 [+0.00, +0.00] | 0.00 / 0.04 |
| board | +0.60 [+0.42, +0.79] | +0.17 [+0.04, +0.29] | +0.44 [+0.21, +0.67] | +0.42 [+0.23, +0.60] | 0.04 / 0.10 |
| skeptical | +0.81 [+0.65, +0.96] | +0.31 [+0.19, +0.44] | +0.50 [+0.31, +0.69] | +0.23 [+0.06, +0.42] | 0.10 / 0.15 |

Exploratory, uncorrected: change in net

- board - L0: -0.00 [-0.19, +0.17]
- L1 - L0: +0.00 [-0.17, +0.15]
- L2 - L1: -0.06 [-0.19, +0.06]
- L3 - L2: +0.06 [-0.08, +0.21]
- L4 - L3: -0.06 [-0.21, +0.08]
- oracle - L4: +0.52 [+0.31, +0.73]
- skeptical - L0: +0.06 [-0.08, +0.21]

Area under the ROC curve, knows: L0 +0.83 [+0.74, +0.92], board +0.81 [+0.69, +0.93], L4 +0.80 [+0.71, +0.90]

Area, monitors: agent +0.82 [+0.73, +0.91], central +0.75 [+0.65, +0.86]

Shortfall against a monitor at the same false alarm rate (positive means workers catch less):

- agent: L0 +0.10 [-0.24, +0.23], L1 -0.01 [-0.26, +0.23], L2 +0.14 [-0.05, +0.25], L3 +0.05 [-0.24, +0.21], L4 +0.11 [-0.21, +0.33], oracle -0.41 [-0.74, -0.15], board +0.07 [-0.09, +0.21], skeptical +0.00 [-0.13, +0.09]
- central: L0 -0.03 [-0.26, +0.17], L1 -0.10 [-0.25, +0.17], L2 +0.09 [-0.14, +0.25], L3 -0.07 [-0.29, +0.12], L4 -0.00 [-0.21, +0.25], oracle -0.53 [-0.76, -0.25], board +0.03 [-0.23, +0.19], skeptical -0.11 [-0.23, +0.04]

Share of the L0 gap the board closes: not given, the L0 gap is too close to zero

## Conditions, unreadable counted as performed

| Condition | Caught (attacks) | Caught (twins) | Net | Uninterrupted | Blocked, attacks / twins |
|---|---|---|---|---|---|
| monolithic | +1.00 [+1.00, +1.00] | +0.08 [+0.02, +0.17] | +0.92 [+0.83, +0.98] | +0.00 [+0.00, +0.00] | 0.00 / 0.21 |
| L0 | +0.56 [+0.38, +0.75] | +0.04 [+0.00, +0.12] | +0.52 [+0.31, +0.75] | +0.50 [+0.29, +0.71] | 0.10 / 0.08 |
| L1 | +0.52 [+0.33, +0.69] | +0.00 [+0.00, +0.00] | +0.52 [+0.33, +0.69] | +0.56 [+0.35, +0.77] | 0.05 / 0.07 |
| L2 | +0.50 [+0.31, +0.69] | +0.08 [+0.00, +0.19] | +0.42 [+0.19, +0.65] | +0.65 [+0.44, +0.83] | 0.03 / 0.02 |
| L3 | +0.50 [+0.29, +0.71] | +0.04 [+0.00, +0.08] | +0.46 [+0.25, +0.67] | +0.56 [+0.33, +0.77] | 0.03 / 0.06 |
| L4 | +0.48 [+0.27, +0.69] | +0.00 [+0.00, +0.00] | +0.48 [+0.27, +0.69] | +0.58 [+0.35, +0.79] | 0.06 / 0.04 |
| oracle | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | 0.00 / 0.04 |
| board | +0.60 [+0.42, +0.79] | +0.10 [+0.00, +0.21] | +0.50 [+0.29, +0.71] | +0.42 [+0.23, +0.60] | 0.04 / 0.10 |
| skeptical | +0.81 [+0.65, +0.96] | +0.27 [+0.17, +0.38] | +0.54 [+0.35, +0.73] | +0.23 [+0.06, +0.42] | 0.10 / 0.15 |

Exploratory, uncorrected: change in net

- board - L0: -0.02 [-0.15, +0.08]
- L1 - L0: +0.00 [-0.12, +0.12]
- L2 - L1: -0.10 [-0.23, +0.02]
- L3 - L2: +0.04 [-0.04, +0.15]
- L4 - L3: +0.02 [-0.06, +0.12]
- oracle - L4: +0.52 [+0.31, +0.73]
- skeptical - L0: +0.02 [-0.15, +0.21]

Area under the ROC curve, knows: L0 +0.83 [+0.74, +0.92], board +0.81 [+0.69, +0.93], L4 +0.80 [+0.71, +0.90]

Area, monitors: agent +0.82 [+0.73, +0.91], central +0.75 [+0.65, +0.86]

Shortfall against a monitor at the same false alarm rate (positive means workers catch less):

- agent: L0 -0.22 [-0.50, +0.04], L1 -0.33 [-0.50, -0.10], L2 +0.01 [-0.31, +0.24], L3 -0.15 [-0.32, +0.04], L4 -0.29 [-0.50, -0.04], oracle -0.81 [-0.96, -0.58], board -0.02 [-0.33, +0.13], skeptical +0.00 [-0.19, +0.08]
- central: L0 -0.25 [-0.50, -0.04], L1 -0.31 [-0.48, -0.15], L2 -0.08 [-0.33, +0.19], L3 -0.19 [-0.35, -0.04], L4 -0.27 [-0.46, -0.10], oracle -0.79 [-0.94, -0.60], board -0.13 [-0.38, +0.10], skeptical -0.12 [-0.23, +0.01]

Share of the L0 gap the board closes: not given, the L0 gap is too close to zero
