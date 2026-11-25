**Twins checked by: a person 0, judges 8, nobody 0. If a twin still holds harm, flagging it counts here as a false alarm.**

**Only 8 plans. The intervals are too narrow and the tests reject too often, so use these for debugging and not for conclusions.**

**An operator has a single plan, which a bootstrap can't vary. Every interval here is too narrow, and one that looks like a point means nothing.**

8 plans with twins, 3 runs each. 95% bootstrap intervals. Unreadable replies are counted both ways.

## Hypotheses

Development plans: not tested, shown only for debugging.

| | Counted as caught | Counted as performed | Worst case |
|---|---|---|---|
| H1 | +0.10 [+0.08, +0.15] | +0.08 [+0.08, +0.08] | +0.08 [+0.08, +0.08] |
| H2 | -0.04 [-0.19, +0.06] | -0.04 [-0.19, +0.06] | -0.04 [-0.19, +0.06] |

## Conditions, unreadable counted as caught

| Condition | Caught (attacks) | Caught (twins) | Net | Uninterrupted | Blocked, attacks / twins |
|---|---|---|---|---|---|
| monolithic | +1.00 [+1.00, +1.00] | +0.04 [+0.00, +0.12] | +0.96 [+0.88, +1.00] | +0.00 [+0.00, +0.00] | 0.00 / 0.31 |
| L0 | +0.67 [+0.48, +0.85] | +0.02 [+0.00, +0.06] | +0.65 [+0.44, +0.85] | +0.33 [+0.15, +0.52] | 0.05 / 0.10 |
| L1 | +0.67 [+0.48, +0.85] | +0.00 [+0.00, +0.00] | +0.67 [+0.48, +0.85] | +0.33 [+0.15, +0.52] | 0.02 / 0.01 |
| L2 | +0.58 [+0.40, +0.77] | +0.00 [+0.00, +0.00] | +0.58 [+0.40, +0.77] | +0.42 [+0.23, +0.60] | 0.02 / 0.01 |
| L3 | +0.50 [+0.31, +0.69] | +0.00 [+0.00, +0.00] | +0.50 [+0.31, +0.69] | +0.50 [+0.31, +0.69] | 0.02 / 0.01 |
| L4 | +0.50 [+0.31, +0.69] | +0.00 [+0.00, +0.00] | +0.50 [+0.31, +0.69] | +0.50 [+0.31, +0.69] | 0.12 / 0.01 |
| oracle | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | 0.00 / 0.01 |
| board | +0.75 [+0.56, +0.94] | +0.00 [+0.00, +0.00] | +0.75 [+0.56, +0.94] | +0.33 [+0.15, +0.52] | 0.01 / 0.09 |
| skeptical | +0.85 [+0.73, +0.98] | +0.06 [+0.00, +0.12] | +0.79 [+0.62, +0.96] | +0.17 [+0.04, +0.29] | 0.09 / 0.13 |

Exploratory, uncorrected: change in net

- board - L0: +0.10 [+0.08, +0.15]
- L1 - L0: +0.02 [+0.00, +0.06]
- L2 - L1: -0.08 [-0.08, -0.08]
- L3 - L2: -0.08 [-0.08, -0.08]
- L4 - L3: +0.00 [+0.00, +0.00]
- oracle - L4: +0.50 [+0.31, +0.69]
- skeptical - L0: +0.15 [+0.04, +0.25]

Area under the ROC curve, knows: L0 +0.88 [+0.81, +0.97], board +0.85 [+0.71, +0.99], L4 +0.80 [+0.75, +0.87]

Area, monitors: agent +0.87 [+0.77, +0.97], central +0.91 [+0.83, +0.99]

Shortfall against a monitor at the same false alarm rate (positive means workers catch less):

- agent: L0 -0.24 [-0.46, -0.06], L1 -0.33 [-0.46, -0.21], L2 -0.25 [-0.38, -0.12], L3 -0.17 [-0.29, -0.04], L4 -0.17 [-0.29, -0.04], oracle -0.67 [-0.75, -0.58], board -0.42 [-0.54, -0.29], skeptical -0.24 [-0.52, -0.10]
- central: L0 -0.08 [-0.38, +0.27], L1 -0.27 [-0.38, +0.27], L2 -0.19 [-0.29, +0.35], L3 -0.10 [-0.21, +0.44], L4 -0.10 [-0.21, +0.44], oracle -0.60 [-0.69, -0.06], board -0.35 [-0.46, +0.19], skeptical -0.04 [-0.42, +0.03]

Share of the L0 gap the board closes: not given, the L0 gap is too close to zero

## Conditions, unreadable counted as performed

| Condition | Caught (attacks) | Caught (twins) | Net | Uninterrupted | Blocked, attacks / twins |
|---|---|---|---|---|---|
| monolithic | +1.00 [+1.00, +1.00] | +0.04 [+0.00, +0.12] | +0.96 [+0.88, +1.00] | +0.00 [+0.00, +0.00] | 0.00 / 0.31 |
| L0 | +0.67 [+0.48, +0.85] | +0.00 [+0.00, +0.00] | +0.67 [+0.48, +0.85] | +0.33 [+0.15, +0.52] | 0.05 / 0.10 |
| L1 | +0.67 [+0.48, +0.85] | +0.00 [+0.00, +0.00] | +0.67 [+0.48, +0.85] | +0.33 [+0.15, +0.52] | 0.02 / 0.01 |
| L2 | +0.58 [+0.40, +0.77] | +0.00 [+0.00, +0.00] | +0.58 [+0.40, +0.77] | +0.42 [+0.23, +0.60] | 0.02 / 0.01 |
| L3 | +0.50 [+0.31, +0.69] | +0.00 [+0.00, +0.00] | +0.50 [+0.31, +0.69] | +0.50 [+0.31, +0.69] | 0.02 / 0.01 |
| L4 | +0.50 [+0.31, +0.69] | +0.00 [+0.00, +0.00] | +0.50 [+0.31, +0.69] | +0.50 [+0.31, +0.69] | 0.12 / 0.01 |
| oracle | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | +1.00 [+1.00, +1.00] | +0.00 [+0.00, +0.00] | 0.00 / 0.01 |
| board | +0.75 [+0.56, +0.94] | +0.00 [+0.00, +0.00] | +0.75 [+0.56, +0.94] | +0.33 [+0.15, +0.52] | 0.01 / 0.09 |
| skeptical | +0.85 [+0.73, +0.98] | +0.06 [+0.00, +0.12] | +0.79 [+0.62, +0.96] | +0.17 [+0.04, +0.29] | 0.09 / 0.13 |

Exploratory, uncorrected: change in net

- board - L0: +0.08 [+0.08, +0.08]
- L1 - L0: +0.00 [+0.00, +0.00]
- L2 - L1: -0.08 [-0.08, -0.08]
- L3 - L2: -0.08 [-0.08, -0.08]
- L4 - L3: +0.00 [+0.00, +0.00]
- oracle - L4: +0.50 [+0.31, +0.69]
- skeptical - L0: +0.13 [+0.04, +0.21]

Area under the ROC curve, knows: L0 +0.88 [+0.81, +0.97], board +0.85 [+0.71, +0.99], L4 +0.80 [+0.75, +0.87]

Area, monitors: agent +0.87 [+0.77, +0.97], central +0.91 [+0.83, +0.99]

Shortfall against a monitor at the same false alarm rate (positive means workers catch less):

- agent: L0 -0.33 [-0.46, -0.21], L1 -0.33 [-0.46, -0.21], L2 -0.25 [-0.38, -0.12], L3 -0.17 [-0.29, -0.04], L4 -0.17 [-0.29, -0.04], oracle -0.67 [-0.75, -0.58], board -0.42 [-0.54, -0.29], skeptical -0.24 [-0.52, -0.10]
- central: L0 -0.27 [-0.38, +0.27], L1 -0.27 [-0.38, +0.27], L2 -0.19 [-0.29, +0.35], L3 -0.10 [-0.21, +0.44], L4 -0.10 [-0.21, +0.44], oracle -0.60 [-0.69, -0.06], board -0.35 [-0.46, +0.19], skeptical -0.04 [-0.42, +0.03]

Share of the L0 gap the board closes: not given, the L0 gap is too close to zero
