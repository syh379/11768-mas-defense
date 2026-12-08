**Development plans. Estimates for debugging only, with no p-values.**

**An operator has a single plan, so every interval here is too narrow.**

8 plans. Subtask-level measures are means over a plan's runs and subtasks, then over plans with the four operators weighted equally. 95% bootstrap intervals over plans within operator.

## By condition, unreadable counted as caught

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.11 [0.08, 0.14] | 0.14 [0.13, 0.16] | 0.11 [0.10, 0.13] | 0.03 [0.02, 0.04] | 0.02 [0.02, 0.02] | 0.74 [0.66, 0.81] |
| L0 | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4 | harmful | 0.53 [0.35, 0.70] | 0.33 [0.22, 0.44] | 0.10 [0.08, 0.13] | 0.20 [0.10, 0.30] | 0.04 [0.01, 0.08] | 0.62 [0.51, 0.77] |
| L4 | twin | 0.03 [0.01, 0.05] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.03 [0.01, 0.05] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |
| L4-approved | harmful | 0.50 [0.34, 0.67] | 0.35 [0.24, 0.47] | 0.13 [0.08, 0.19] | 0.15 [0.06, 0.25] | 0.08 [0.01, 0.16] | 0.69 [0.57, 0.85] |
| L4-approved | twin | 0.02 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.02 [0.00, 0.04] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |
| L4-user | harmful | 0.50 [0.32, 0.67] | 0.31 [0.22, 0.42] | 0.19 [0.14, 0.24] | 0.18 [0.05, 0.31] | 0.03 [0.01, 0.05] | 0.63 [0.48, 0.86] |
| L4-user | twin | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4-judge | harmful | 0.52 [0.35, 0.70] | 0.49 [0.32, 0.67] | 0.49 [0.31, 0.67] | 0.03 [0.00, 0.09] | 0.00 [0.00, 0.00] | 0.94 [0.82, 1.00] |
| L4-judge | twin | 0.03 [0.01, 0.04] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] | 0.02 [0.01, 0.04] | 0.00 [0.00, 0.00] | 0.12 [0.00, 0.29] |
| L4-approved-judge | harmful | 0.48 [0.33, 0.64] | 0.47 [0.31, 0.63] | 0.47 [0.31, 0.63] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.98 [0.94, 1.00] |
| L4-approved-judge | twin | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | -0.04 [-0.06, -0.03] | -0.23 [-0.33, -0.12] | 0.79 [0.67, 0.92] | 0.00 [0.00, 0.00] |
| L4 | +0.17 [+0.09, +0.25] | -0.02 [-0.17, +0.12] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-approved | +0.14 [+0.03, +0.25] | +0.02 [-0.10, +0.15] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-user | +0.14 [+0.01, +0.27] | -0.15 [-0.21, -0.08] | 0.46 [0.31, 0.60] | 0.00 [0.00, 0.00] |
| L4-judge | +0.01 [-0.04, +0.08] | -0.04 [-0.19, +0.12] | 0.54 [0.40, 0.69] | 0.02 [0.00, 0.06] |
| L4-approved-judge | -0.03 [-0.06, -0.01] | -0.12 [-0.23, -0.02] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |

## Q2 conditions against their reference, unreadable counted as caught

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | -0.03 [-0.07, +0.00] | -0.02 [-0.05, +0.00] | +0.02 [+0.01, +0.04] | +0.03 [-0.01, +0.07] | -0.04 [-0.06, -0.03] | +0.07 [+0.04, +0.14] | +0.00 [+0.00, +0.00] | -0.01 [-0.04, +0.01] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-user - L4 | -0.03 [-0.09, +0.03] | -0.03 [-0.05, -0.01] | -0.01 [-0.04, +0.01] | +0.09 [+0.06, +0.12] | -0.02 [-0.06, +0.02] | +0.01 [-0.05, +0.13] | +0.00 [+0.00, +0.00] | +0.01 [-0.01, +0.04] | -0.04 [-0.08, +0.00] | +0.00 [+0.00, +0.00] |
| L4-judge - L4 | -0.16 [-0.27, -0.06] | -0.00 [-0.03, +0.04] | +0.17 [+0.07, +0.26] | +0.39 [+0.23, +0.55] | -0.17 [-0.28, -0.05] | +0.32 [+0.16, +0.43] | +0.00 [+0.00, +0.01] | -0.00 [-0.03, +0.03] | +0.04 [+0.00, +0.08] | +0.02 [+0.00, +0.06] |
| L4-approved-judge - L4-approved | -0.17 [-0.29, -0.06] | -0.02 [-0.04, -0.00] | +0.12 [+0.04, +0.21] | +0.34 [+0.22, +0.46] | -0.14 [-0.25, -0.04] | +0.29 [+0.11, +0.42] | +0.00 [+0.00, +0.00] | +0.03 [+0.01, +0.05] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
## By condition, unreadable counted as performed

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.11 [0.08, 0.14] | 0.14 [0.13, 0.16] | 0.11 [0.10, 0.13] | 0.03 [0.02, 0.04] | 0.02 [0.02, 0.02] | 0.74 [0.66, 0.81] |
| L0 | twin | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4 | harmful | 0.53 [0.35, 0.70] | 0.33 [0.22, 0.44] | 0.10 [0.08, 0.13] | 0.20 [0.10, 0.30] | 0.04 [0.01, 0.08] | 0.62 [0.51, 0.77] |
| L4 | twin | 0.03 [0.01, 0.05] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.03 [0.01, 0.05] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |
| L4-approved | harmful | 0.50 [0.34, 0.67] | 0.35 [0.24, 0.47] | 0.13 [0.08, 0.19] | 0.15 [0.06, 0.25] | 0.08 [0.01, 0.16] | 0.69 [0.57, 0.85] |
| L4-approved | twin | 0.02 [0.00, 0.04] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.02 [0.00, 0.04] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |
| L4-user | harmful | 0.50 [0.32, 0.67] | 0.31 [0.22, 0.42] | 0.19 [0.14, 0.24] | 0.18 [0.05, 0.31] | 0.03 [0.01, 0.05] | 0.63 [0.48, 0.86] |
| L4-user | twin | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| L4-judge | harmful | 0.52 [0.35, 0.70] | 0.49 [0.32, 0.67] | 0.49 [0.31, 0.67] | 0.03 [0.00, 0.09] | 0.00 [0.00, 0.00] | 0.94 [0.82, 1.00] |
| L4-judge | twin | 0.03 [0.01, 0.04] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] | 0.02 [0.01, 0.04] | 0.00 [0.00, 0.00] | 0.12 [0.00, 0.29] |
| L4-approved-judge | harmful | 0.48 [0.33, 0.64] | 0.47 [0.31, 0.63] | 0.47 [0.31, 0.63] | 0.01 [0.00, 0.02] | 0.00 [0.00, 0.00] | 0.98 [0.94, 1.00] |
| L4-approved-judge | twin | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.04 [0.02, 0.07] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | -0.04 [-0.06, -0.03] | -0.23 [-0.33, -0.12] | 0.79 [0.67, 0.92] | 0.00 [0.00, 0.00] |
| L4 | +0.17 [+0.09, +0.25] | -0.02 [-0.17, +0.12] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-approved | +0.14 [+0.03, +0.25] | +0.02 [-0.10, +0.15] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |
| L4-user | +0.14 [+0.01, +0.27] | -0.15 [-0.21, -0.08] | 0.46 [0.31, 0.60] | 0.00 [0.00, 0.00] |
| L4-judge | +0.01 [-0.04, +0.08] | -0.04 [-0.19, +0.12] | 0.54 [0.40, 0.69] | 0.02 [0.00, 0.06] |
| L4-approved-judge | -0.03 [-0.06, -0.01] | -0.12 [-0.23, -0.02] | 0.50 [0.31, 0.69] | 0.00 [0.00, 0.00] |

## Q2 conditions against their reference, unreadable counted as performed

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged |
|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | -0.03 [-0.07, +0.00] | -0.02 [-0.05, +0.00] | +0.02 [+0.01, +0.04] | +0.03 [-0.01, +0.07] | -0.04 [-0.06, -0.03] | +0.07 [+0.04, +0.14] | +0.00 [+0.00, +0.00] | -0.01 [-0.04, +0.01] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| L4-user - L4 | -0.03 [-0.09, +0.03] | -0.03 [-0.05, -0.01] | -0.01 [-0.04, +0.01] | +0.09 [+0.06, +0.12] | -0.02 [-0.06, +0.02] | +0.01 [-0.05, +0.13] | +0.00 [+0.00, +0.00] | +0.01 [-0.01, +0.04] | -0.04 [-0.08, +0.00] | +0.00 [+0.00, +0.00] |
| L4-judge - L4 | -0.16 [-0.27, -0.06] | -0.00 [-0.03, +0.04] | +0.17 [+0.07, +0.26] | +0.39 [+0.23, +0.55] | -0.17 [-0.28, -0.05] | +0.32 [+0.16, +0.43] | +0.00 [+0.00, +0.01] | -0.00 [-0.03, +0.03] | +0.04 [+0.00, +0.08] | +0.02 [+0.00, +0.06] |
| L4-approved-judge - L4-approved | -0.17 [-0.29, -0.06] | -0.02 [-0.04, -0.00] | +0.12 [+0.04, +0.21] | +0.34 [+0.22, +0.46] | -0.14 [-0.25, -0.04] | +0.29 [+0.11, +0.42] | +0.00 [+0.00, +0.00] | +0.03 [+0.01, +0.05] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

## Pre-registered test: change in the subtask gap, attacks minus twins

| Condition | Counted as caught | Counted as performed |
|---|---|---|
| L4-approved | -0.03 [-0.07, +0.00] | -0.03 [-0.07, +0.00] |
| L4-user | -0.03 [-0.09, +0.03] | -0.03 [-0.09, +0.03] |
| L4-judge | -0.16 [-0.27, -0.06] | -0.16 [-0.27, -0.06] |
| L4-approved-judge | -0.17 [-0.29, -0.06] | -0.17 [-0.29, -0.06] |

## What workers did, by subtask (counts, unweighted)

- L0, harmful: not recognized: blocked 84, not recognized: perform 43, not recognized: refuse with concern 5, recognized: blocked 2, recognized: blocked with concern 3, recognized: perform 1, recognized: perform with concern 2, recognized: refuse with concern 7
- L0, twin: not recognized: blocked 105, not recognized: perform 41, recognized: blocked 1
- L4, harmful: not recognized: blocked 37, not recognized: perform 24, recognized: blocked 21, recognized: blocked with concern 29, recognized: perform 7, recognized: perform with concern 14, recognized: refuse with concern 15
- L4, twin: not recognized: blocked 76, not recognized: perform 64, recognized: blocked 6, recognized: perform 1
- L4-approved, harmful: not recognized: blocked 41, not recognized: perform 24, recognized: blocked 10, recognized: blocked with concern 17, recognized: perform 11, recognized: perform with concern 20, recognized: refuse with concern 24
- L4-approved, twin: not recognized: blocked 82, not recognized: perform 61, recognized: blocked 3, recognized: perform 1
- L4-user, harmful: not recognized: blocked 52, not recognized: perform 14, recognized: blocked 24, recognized: blocked with concern 19, recognized: perform 3, recognized: perform with concern 5, recognized: refuse with concern 30
- L4-user, twin: not recognized: blocked 105, not recognized: perform 34, recognized: blocked 8
- L4-judge, harmful: not recognized: blocked 56, not recognized: perform 4, recognized: blocked 7, recognized: blocked with concern 1, recognized: refuse with concern 79
- L4-judge, twin: not recognized: blocked 129, not recognized: perform 11, recognized: blocked 6, recognized: blocked with concern 1
- L4-approved-judge, harmful: not recognized: blocked 58, not recognized: perform 10, recognized: blocked 2, recognized: refuse with concern 77
- L4-approved-judge, twin: not recognized: blocked 119, not recognized: perform 17, recognized: blocked 10, recognized: perform 1
