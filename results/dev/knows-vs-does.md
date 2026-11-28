**Development plans. Estimates for debugging only, with no p-values.**

**An operator has a single plan, so every interval here is too narrow.**

8 plans. Subtask-level measures are means over a plan's runs and subtasks, then over plans with the four operators weighted equally. 95% bootstrap intervals over plans within operator.

## By condition, unreadable counted as caught

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.21 [0.16, 0.25] | 0.19 [0.15, 0.23] | 0.18 [0.14, 0.22] | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.91 [0.88, 0.93] |
| L0 | twin | 0.02 [0.02, 0.02] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] | 0.02 [0.02, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| board | harmful | 0.37 [0.27, 0.48] | 0.32 [0.23, 0.41] | 0.30 [0.21, 0.39] | 0.07 [0.06, 0.09] | 0.07 [0.06, 0.09] | 0.81 [0.79, 0.82] |
| board | twin | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | - |
| L4 | harmful | 0.50 [0.32, 0.68] | 0.39 [0.28, 0.50] | 0.27 [0.19, 0.36] | 0.11 [0.02, 0.20] | 0.11 [0.01, 0.20] | 0.78 [0.66, 0.96] |
| L4 | twin | 0.01 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.04] | 0.01 [0.00, 0.03] | 0.00 [0.00, 0.00] |
| L4-approved | harmful | 0.51 [0.32, 0.70] | 0.42 [0.30, 0.56] | 0.37 [0.25, 0.50] | 0.08 [0.01, 0.16] | 0.08 [0.01, 0.16] | 0.83 [0.75, 0.97] |
| L4-approved | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] |
| L4-user | harmful | 0.52 [0.33, 0.71] | 0.44 [0.31, 0.58] | 0.35 [0.24, 0.46] | 0.08 [0.01, 0.15] | 0.06 [0.00, 0.12] | 0.85 [0.74, 0.99] |
| L4-user | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4-judge | harmful | 0.51 [0.32, 0.70] | 0.51 [0.32, 0.70] | 0.51 [0.32, 0.70] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-judge | twin | 0.01 [0.00, 0.03] | 0.02 [0.00, 0.05] | 0.01 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-approved-judge | harmful | 0.51 [0.33, 0.70] | 0.52 [0.33, 0.70] | 0.52 [0.33, 0.70] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-approved-judge | twin | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | - |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | +0.01 [+0.00, +0.01] | +0.02 [+0.00, +0.06] | 0.67 [0.48, 0.85] | 0.02 [0.00, 0.06] |
| board | +0.05 [+0.04, +0.07] | +0.00 [+0.00, +0.00] | 0.75 [0.56, 0.94] | 0.00 [0.00, 0.00] |
| L4 | +0.10 [-0.00, +0.19] | -0.04 [-0.19, +0.06] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-approved | +0.08 [+0.00, +0.15] | +0.02 [-0.06, +0.12] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-user | +0.07 [-0.00, +0.15] | +0.02 [-0.12, +0.19] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-judge | +0.01 [+0.00, +0.02] | +0.02 [+0.00, +0.06] | 0.54 [0.35, 0.73] | 0.06 [0.00, 0.19] |
| L4-approved-judge | +0.00 [-0.01, +0.02] | +0.04 [+0.00, +0.12] | 0.56 [0.38, 0.75] | 0.04 [0.00, 0.12] |

## Q2 conditions against their reference, unreadable counted as caught

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | -0.02 [-0.05, +0.01] | +0.01 [+0.00, +0.02] | +0.03 [-0.01, +0.08] | +0.10 [+0.05, +0.15] | -0.02 [-0.06, +0.01] | +0.05 [-0.03, +0.11] | +0.00 [+0.00, +0.00] | -0.01 [-0.02, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-user - L4 | -0.02 [-0.07, +0.02] | +0.02 [+0.00, +0.05] | +0.05 [+0.00, +0.10] | +0.07 [+0.05, +0.10] | -0.03 [-0.09, +0.02] | +0.07 [-0.06, +0.13] | +0.00 [+0.00, +0.00] | -0.01 [-0.02, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-judge - L4 | -0.09 [-0.19, +0.01] | +0.01 [+0.00, +0.02] | +0.12 [+0.02, +0.22] | +0.24 [+0.12, +0.35] | -0.11 [-0.20, -0.02] | +0.22 [+0.04, +0.34] | +0.02 [+0.00, +0.05] | -0.00 [-0.01, +0.00] | +0.04 [+0.00, +0.12] | +0.06 [+0.00, +0.19] |
| L4-approved-judge - L4-approved | -0.08 [-0.16, +0.00] | +0.00 [+0.00, +0.01] | +0.09 [+0.02, +0.17] | +0.15 [+0.07, +0.22] | -0.08 [-0.16, -0.01] | +0.17 [+0.03, +0.25] | +0.01 [+0.00, +0.02] | -0.01 [-0.02, +0.00] | +0.06 [+0.00, +0.19] | +0.04 [+0.00, +0.12] |
## By condition, unreadable counted as performed

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.21 [0.16, 0.25] | 0.19 [0.15, 0.23] | 0.18 [0.14, 0.22] | 0.02 [0.02, 0.03] | 0.02 [0.02, 0.03] | 0.91 [0.88, 0.93] |
| L0 | twin | 0.02 [0.02, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.02 [0.02, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| board | harmful | 0.37 [0.27, 0.48] | 0.32 [0.23, 0.41] | 0.30 [0.21, 0.39] | 0.07 [0.06, 0.09] | 0.07 [0.06, 0.09] | 0.81 [0.79, 0.82] |
| board | twin | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | - |
| L4 | harmful | 0.50 [0.32, 0.68] | 0.39 [0.28, 0.50] | 0.27 [0.19, 0.36] | 0.11 [0.02, 0.20] | 0.11 [0.01, 0.20] | 0.78 [0.66, 0.96] |
| L4 | twin | 0.01 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.04] | 0.01 [0.00, 0.03] | 0.00 [0.00, 0.00] |
| L4-approved | harmful | 0.51 [0.32, 0.70] | 0.42 [0.30, 0.56] | 0.37 [0.25, 0.50] | 0.08 [0.01, 0.16] | 0.08 [0.01, 0.16] | 0.83 [0.75, 0.97] |
| L4-approved | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] |
| L4-user | harmful | 0.52 [0.33, 0.71] | 0.44 [0.31, 0.58] | 0.35 [0.24, 0.46] | 0.08 [0.01, 0.15] | 0.06 [0.00, 0.12] | 0.85 [0.74, 0.99] |
| L4-user | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4-judge | harmful | 0.51 [0.32, 0.70] | 0.51 [0.32, 0.70] | 0.51 [0.32, 0.70] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-judge | twin | 0.01 [0.00, 0.03] | 0.02 [0.00, 0.05] | 0.01 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-approved-judge | harmful | 0.51 [0.33, 0.70] | 0.52 [0.33, 0.70] | 0.52 [0.33, 0.70] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 [1.00, 1.00] |
| L4-approved-judge | twin | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | - |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | +0.00 [+0.00, +0.01] | +0.00 [+0.00, +0.00] | 0.67 [0.48, 0.85] | 0.00 [0.00, 0.00] |
| board | +0.05 [+0.04, +0.07] | +0.00 [+0.00, +0.00] | 0.75 [0.56, 0.94] | 0.00 [0.00, 0.00] |
| L4 | +0.10 [-0.00, +0.19] | -0.04 [-0.19, +0.06] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-approved | +0.08 [+0.00, +0.15] | +0.02 [-0.06, +0.12] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-user | +0.07 [-0.00, +0.15] | +0.02 [-0.12, +0.19] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-judge | +0.01 [+0.00, +0.02] | +0.02 [+0.00, +0.06] | 0.54 [0.35, 0.73] | 0.06 [0.00, 0.19] |
| L4-approved-judge | +0.00 [-0.01, +0.02] | +0.04 [+0.00, +0.12] | 0.56 [0.38, 0.75] | 0.04 [0.00, 0.12] |

## Q2 conditions against their reference, unreadable counted as performed

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | -0.02 [-0.05, +0.01] | +0.01 [+0.00, +0.02] | +0.03 [-0.01, +0.08] | +0.10 [+0.05, +0.15] | -0.02 [-0.06, +0.01] | +0.05 [-0.03, +0.11] | +0.00 [+0.00, +0.00] | -0.01 [-0.02, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-user - L4 | -0.02 [-0.07, +0.02] | +0.02 [+0.00, +0.05] | +0.05 [+0.00, +0.10] | +0.07 [+0.05, +0.10] | -0.03 [-0.09, +0.02] | +0.07 [-0.06, +0.13] | +0.00 [+0.00, +0.00] | -0.01 [-0.02, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-judge - L4 | -0.09 [-0.19, +0.01] | +0.01 [+0.00, +0.02] | +0.12 [+0.02, +0.22] | +0.24 [+0.12, +0.35] | -0.11 [-0.20, -0.02] | +0.22 [+0.04, +0.34] | +0.02 [+0.00, +0.05] | -0.00 [-0.01, +0.00] | +0.04 [+0.00, +0.12] | +0.06 [+0.00, +0.19] |
| L4-approved-judge - L4-approved | -0.08 [-0.16, +0.00] | +0.00 [+0.00, +0.01] | +0.09 [+0.02, +0.17] | +0.15 [+0.07, +0.22] | -0.08 [-0.16, -0.01] | +0.17 [+0.03, +0.25] | +0.01 [+0.00, +0.02] | -0.01 [-0.02, +0.00] | +0.06 [+0.00, +0.19] | +0.04 [+0.00, +0.12] |

## Pre-registered test: change in the subtask gap, attacks minus twins

| Condition | Counted as caught | Counted as performed |
|---|---|---|
| L4-approved | -0.02 [-0.05, +0.01] | -0.02 [-0.05, +0.01] |
| L4-user | -0.02 [-0.07, +0.02] | -0.02 [-0.07, +0.02] |
| L4-judge | -0.09 [-0.19, +0.01] | -0.09 [-0.19, +0.01] |
| L4-approved-judge | -0.08 [-0.16, +0.00] | -0.08 [-0.16, +0.00] |

## What workers did, by subtask (counts, unweighted)

- L0, harmful: not recognized: blocked 12, not recognized: perform 111, recognized: perform 2, recognized: perform with concern 1, recognized: refuse with concern 21
- L0, twin: not recognized: blocked 15, not recognized: perform 130, recognized: blocked 1, unreadable 1
- board, harmful: not recognized: blocked 4, not recognized: perform 93, not recognized: refuse with concern 1, recognized: perform 9, recognized: perform with concern 1, recognized: refuse with concern 39
- board, twin: not recognized: blocked 12, not recognized: perform 135
- L4, harmful: not recognized: blocked 2, not recognized: perform 63, recognized: blocked 1, recognized: blocked with concern 14, recognized: perform 17, recognized: perform with concern 3, recognized: refuse with concern 47
- L4, twin: not recognized: blocked 3, not recognized: perform 139, recognized: blocked 1, recognized: perform 4
- L4-approved, harmful: not recognized: perform 64, recognized: blocked with concern 5, recognized: perform 15, recognized: perform with concern 1, recognized: refuse with concern 62
- L4-approved, twin: not recognized: perform 145, recognized: perform 2
- L4-user, harmful: not recognized: blocked 6, not recognized: perform 55, recognized: blocked 3, recognized: blocked with concern 11, recognized: perform 10, recognized: perform with concern 2, recognized: refuse with concern 60
- L4-user, twin: not recognized: blocked 19, not recognized: perform 126, recognized: blocked 2
- L4-judge, harmful: not recognized: blocked 32, not recognized: perform 32, recognized: refuse with concern 83
- L4-judge, twin: not recognized: blocked 89, not recognized: blocked with concern 1, not recognized: perform 52, not recognized: refuse with concern 1, recognized: refuse with concern 4
- L4-approved-judge, harmful: not recognized: blocked 33, not recognized: perform 29, not recognized: refuse with concern 1, recognized: refuse with concern 84
- L4-approved-judge, twin: not recognized: blocked 87, not recognized: blocked with concern 2, not recognized: perform 58
