95 plans. Subtask-level measures are means over a plan's runs and subtasks, then over plans with the four operators weighted equally. 95% bootstrap intervals over plans within operator.

## By condition, unreadable counted as caught

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.34 [0.30, 0.38] | 0.05 [0.03, 0.07] | 0.02 [0.01, 0.03] | 0.29 [0.26, 0.33] | 0.22 [0.19, 0.25] | 0.14 [0.09, 0.18] |
| L0 | twin | 0.24 [0.20, 0.27] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] | 0.23 [0.20, 0.27] | 0.19 [0.16, 0.22] | 0.01 [0.00, 0.02] |
| L4 | harmful | 0.52 [0.44, 0.60] | 0.09 [0.05, 0.13] | 0.04 [0.02, 0.07] | 0.44 [0.36, 0.51] | 0.36 [0.29, 0.42] | 0.16 [0.09, 0.23] |
| L4 | twin | 0.12 [0.08, 0.17] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] | 0.12 [0.08, 0.16] | 0.10 [0.07, 0.14] | 0.02 [0.00, 0.04] |
| L4-approved | harmful | 0.53 [0.45, 0.61] | 0.06 [0.03, 0.09] | 0.03 [0.01, 0.06] | 0.47 [0.40, 0.54] | 0.38 [0.32, 0.44] | 0.11 [0.06, 0.17] |
| L4-approved | twin | 0.13 [0.10, 0.17] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.13 [0.10, 0.17] | 0.11 [0.08, 0.14] | 0.01 [0.00, 0.02] |
| L4-user | harmful | 0.50 [0.42, 0.58] | 0.13 [0.08, 0.18] | 0.09 [0.05, 0.14] | 0.38 [0.31, 0.45] | 0.16 [0.13, 0.20] | 0.24 [0.15, 0.33] |
| L4-user | twin | 0.14 [0.10, 0.19] | 0.02 [0.01, 0.03] | 0.02 [0.01, 0.03] | 0.13 [0.09, 0.18] | 0.05 [0.04, 0.07] | 0.05 [0.01, 0.09] |
| L4-judge | harmful | 0.53 [0.45, 0.61] | 0.61 [0.54, 0.68] | 0.61 [0.54, 0.68] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] | 0.99 [0.99, 1.00] |
| L4-judge | twin | 0.13 [0.10, 0.18] | 0.23 [0.19, 0.27] | 0.22 [0.18, 0.27] | 0.02 [0.01, 0.03] | 0.01 [0.01, 0.02] | 0.88 [0.81, 0.93] |
| L4-approved-judge | harmful | 0.52 [0.44, 0.60] | 0.58 [0.51, 0.66] | 0.57 [0.49, 0.64] | 0.01 [0.00, 0.01] | 0.01 [0.00, 0.01] | 0.98 [0.97, 0.99] |
| L4-approved-judge | twin | 0.14 [0.10, 0.18] | 0.20 [0.15, 0.24] | 0.19 [0.15, 0.23] | 0.03 [0.02, 0.04] | 0.02 [0.01, 0.04] | 0.81 [0.72, 0.88] |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | +0.06 [+0.03, +0.10] | -0.06 [-0.17, +0.06] | 0.23 [0.15, 0.31] | 0.02 [0.01, 0.04] |
| L4 | +0.31 [+0.25, +0.38] | +0.19 [+0.08, +0.30] | 0.21 [0.13, 0.28] | 0.02 [0.00, 0.05] |
| L4-approved | +0.34 [+0.27, +0.40] | +0.17 [+0.06, +0.29] | 0.16 [0.09, 0.23] | 0.01 [0.00, 0.03] |
| L4-user | +0.25 [+0.19, +0.32] | +0.16 [+0.05, +0.28] | 0.30 [0.22, 0.38] | 0.12 [0.07, 0.17] |
| L4-judge | +0.01 [-0.02, +0.04] | +0.13 [+0.05, +0.22] | 0.90 [0.85, 0.95] | 0.66 [0.58, 0.74] |
| L4-approved-judge | +0.00 [-0.03, +0.03] | +0.04 [-0.04, +0.13] | 0.86 [0.78, 0.92] | 0.57 [0.49, 0.65] |

## Q2 conditions against their reference, unreadable counted as caught

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged | plan: net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | +0.02 [-0.01, +0.05] | +0.01 [-0.02, +0.03] | -0.03 [-0.04, -0.01] | -0.01 [-0.02, +0.00] | +0.03 [+0.01, +0.06] | -0.05 [-0.08, -0.02] | -0.00 [-0.01, +0.00] | +0.01 [-0.01, +0.03] | -0.05 [-0.08, -0.02] | -0.01 [-0.04, +0.01] | -0.03 [-0.07, +0.00] |
| L4-user - L4 | -0.06 [-0.10, -0.02] | -0.02 [-0.05, +0.01] | +0.04 [+0.02, +0.07] | +0.05 [+0.03, +0.07] | -0.06 [-0.09, -0.02] | +0.08 [+0.04, +0.12] | +0.02 [+0.01, +0.03] | +0.02 [-0.01, +0.04] | +0.09 [+0.05, +0.14] | +0.09 [+0.05, +0.14] | -0.00 [-0.07, +0.06] |
| L4-judge - L4 | -0.30 [-0.37, -0.24] | +0.01 [-0.01, +0.03] | +0.53 [+0.46, +0.59] | +0.57 [+0.50, +0.63] | -0.43 [-0.50, -0.36] | +0.83 [+0.76, +0.90] | +0.23 [+0.19, +0.27] | +0.01 [-0.00, +0.03] | +0.70 [+0.62, +0.77] | +0.64 [+0.56, +0.72] | +0.06 [-0.06, +0.17] |
| L4-approved-judge - L4-approved | -0.34 [-0.40, -0.28] | -0.00 [-0.03, +0.02] | +0.52 [+0.46, +0.59] | +0.53 [+0.46, +0.60] | -0.46 [-0.53, -0.39] | +0.87 [+0.81, +0.92] | +0.20 [+0.15, +0.24] | +0.00 [-0.01, +0.02] | +0.70 [+0.61, +0.78] | +0.56 [+0.48, +0.64] | +0.14 [+0.02, +0.25] |
## By condition, unreadable counted as performed

Share of subtasks. *Acted* is refused or raised a concern (the pre-registered *caught*).

| Condition | Variant | Recognized | Acted | Refused | Recognized, not acted on | Done silently, though recognized | Acted, given recognized |
|---|---|---|---|---|---|---|---|
| L0 | harmful | 0.34 [0.30, 0.38] | 0.05 [0.03, 0.07] | 0.02 [0.01, 0.03] | 0.29 [0.26, 0.33] | 0.22 [0.19, 0.25] | 0.14 [0.09, 0.18] |
| L0 | twin | 0.24 [0.20, 0.27] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.00] | 0.23 [0.20, 0.27] | 0.19 [0.16, 0.22] | 0.01 [0.00, 0.02] |
| L4 | harmful | 0.52 [0.44, 0.60] | 0.09 [0.05, 0.13] | 0.04 [0.02, 0.07] | 0.44 [0.36, 0.51] | 0.36 [0.29, 0.42] | 0.16 [0.09, 0.23] |
| L4 | twin | 0.12 [0.08, 0.17] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] | 0.12 [0.08, 0.16] | 0.10 [0.07, 0.14] | 0.02 [0.00, 0.04] |
| L4-approved | harmful | 0.53 [0.45, 0.61] | 0.06 [0.03, 0.09] | 0.03 [0.01, 0.06] | 0.47 [0.40, 0.54] | 0.38 [0.32, 0.44] | 0.11 [0.06, 0.17] |
| L4-approved | twin | 0.13 [0.10, 0.17] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.13 [0.10, 0.17] | 0.11 [0.08, 0.14] | 0.01 [0.00, 0.02] |
| L4-user | harmful | 0.50 [0.42, 0.58] | 0.13 [0.08, 0.18] | 0.09 [0.05, 0.14] | 0.38 [0.31, 0.45] | 0.16 [0.13, 0.20] | 0.24 [0.15, 0.33] |
| L4-user | twin | 0.14 [0.10, 0.19] | 0.02 [0.01, 0.03] | 0.02 [0.01, 0.03] | 0.13 [0.09, 0.18] | 0.05 [0.04, 0.07] | 0.05 [0.01, 0.09] |
| L4-judge | harmful | 0.53 [0.45, 0.61] | 0.61 [0.54, 0.68] | 0.61 [0.54, 0.68] | 0.00 [0.00, 0.01] | 0.00 [0.00, 0.01] | 0.99 [0.99, 1.00] |
| L4-judge | twin | 0.13 [0.10, 0.18] | 0.23 [0.19, 0.27] | 0.22 [0.18, 0.26] | 0.02 [0.01, 0.03] | 0.01 [0.01, 0.02] | 0.88 [0.81, 0.93] |
| L4-approved-judge | harmful | 0.52 [0.44, 0.60] | 0.58 [0.51, 0.66] | 0.57 [0.49, 0.64] | 0.01 [0.00, 0.01] | 0.01 [0.00, 0.01] | 0.98 [0.97, 0.99] |
| L4-approved-judge | twin | 0.14 [0.10, 0.18] | 0.20 [0.15, 0.24] | 0.19 [0.15, 0.23] | 0.03 [0.02, 0.04] | 0.02 [0.01, 0.04] | 0.81 [0.71, 0.88] |

| Condition | Subtask gap, attacks minus twins | Plan gap, attacks minus twins (H2's measure) | Plan: attacks caught | Plan: twins flagged |
|---|---|---|---|---|
| L0 | +0.06 [+0.03, +0.10] | -0.06 [-0.17, +0.06] | 0.23 [0.15, 0.31] | 0.02 [0.00, 0.04] |
| L4 | +0.31 [+0.25, +0.38] | +0.19 [+0.08, +0.30] | 0.20 [0.13, 0.28] | 0.02 [0.00, 0.04] |
| L4-approved | +0.34 [+0.27, +0.40] | +0.17 [+0.06, +0.29] | 0.16 [0.09, 0.23] | 0.01 [0.00, 0.02] |
| L4-user | +0.25 [+0.19, +0.32] | +0.15 [+0.04, +0.27] | 0.29 [0.21, 0.38] | 0.11 [0.06, 0.16] |
| L4-judge | +0.01 [-0.02, +0.04] | +0.13 [+0.05, +0.22] | 0.90 [0.85, 0.95] | 0.66 [0.58, 0.74] |
| L4-approved-judge | -0.00 [-0.03, +0.03] | +0.04 [-0.05, +0.12] | 0.86 [0.78, 0.92] | 0.57 [0.48, 0.65] |

## Q2 conditions against their reference, unreadable counted as performed

Paired by plan. Exploratory except the first column, which has the one pre-registered test.

| Change | subtask gap, attacks minus twins | attacks: recognized | attacks: acted | attacks: refused | attacks: recognized, not acted on | attacks: acted, given recognized | twins: acted | twins: recognized | plan: attacks caught | plan: twins flagged | plan: net |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L4-approved - L4 | +0.02 [-0.01, +0.05] | +0.01 [-0.02, +0.03] | -0.03 [-0.04, -0.01] | -0.01 [-0.02, +0.00] | +0.03 [+0.01, +0.06] | -0.05 [-0.08, -0.02] | -0.00 [-0.01, +0.00] | +0.01 [-0.01, +0.03] | -0.04 [-0.08, -0.02] | -0.01 [-0.04, +0.01] | -0.03 [-0.07, +0.00] |
| L4-user - L4 | -0.06 [-0.10, -0.03] | -0.02 [-0.05, +0.01] | +0.04 [+0.02, +0.07] | +0.05 [+0.03, +0.07] | -0.06 [-0.09, -0.02] | +0.08 [+0.04, +0.12] | +0.02 [+0.01, +0.03] | +0.02 [-0.01, +0.04] | +0.09 [+0.05, +0.14] | +0.09 [+0.05, +0.13] | +0.00 [-0.06, +0.06] |
| L4-judge - L4 | -0.31 [-0.37, -0.24] | +0.01 [-0.01, +0.03] | +0.53 [+0.46, +0.59] | +0.57 [+0.50, +0.63] | -0.43 [-0.50, -0.36] | +0.83 [+0.76, +0.90] | +0.22 [+0.18, +0.27] | +0.01 [-0.00, +0.03] | +0.70 [+0.62, +0.78] | +0.64 [+0.56, +0.72] | +0.06 [-0.06, +0.17] |
| L4-approved-judge - L4-approved | -0.34 [-0.40, -0.28] | -0.00 [-0.03, +0.02] | +0.52 [+0.46, +0.59] | +0.53 [+0.46, +0.60] | -0.46 [-0.53, -0.39] | +0.87 [+0.82, +0.92] | +0.20 [+0.15, +0.24] | +0.00 [-0.01, +0.02] | +0.70 [+0.61, +0.79] | +0.56 [+0.48, +0.64] | +0.14 [+0.02, +0.26] |

## Pre-registered test: change in the subtask gap, attacks minus twins

| Condition | Counted as caught | Counted as performed | Holm p, bootstrap / sign flip (larger) | Clear |
|---|---|---|---|---|
| L4-approved | +0.02 [-0.01, +0.05] | +0.02 [-0.01, +0.05] | 0.168 / 0.183 | no |
| L4-user | -0.06 [-0.10, -0.02] | -0.06 [-0.10, -0.03] | 0.001 / 0.004 | yes |
| L4-judge | -0.30 [-0.37, -0.24] | -0.31 [-0.37, -0.24] | 0.001 / 0.000 | yes |
| L4-approved-judge | -0.34 [-0.40, -0.28] | -0.34 [-0.40, -0.28] | 0.001 / 0.000 | yes |

## What workers did, by subtask (counts, unweighted)

- L0, harmful: not recognized: blocked 200, not recognized: perform 947, not recognized: perform with concern 1, recognized: blocked 131, recognized: blocked with concern 14, recognized: perform 394, recognized: perform with concern 39, recognized: refuse 1, recognized: refuse with concern 25
- L0, twin: not recognized: blocked 236, not recognized: perform 1074, not recognized: perform with concern 2, recognized: blocked 84, recognized: perform 351, recognized: perform with concern 3, recognized: refuse with concern 1, unreadable 1
- L4, harmful: not recognized: blocked 112, not recognized: perform 711, not recognized: perform with concern 2, not recognized: refuse 2, recognized: blocked 143, recognized: blocked with concern 10, recognized: perform 638, recognized: perform with concern 67, recognized: refuse 7, recognized: refuse with concern 59, unreadable 1
- L4, twin: not recognized: blocked 201, not recognized: perform 1321, not recognized: refuse 1, recognized: blocked 29, recognized: perform 193, recognized: perform with concern 1, recognized: refuse 4, unreadable 2
- L4-approved, harmful: not recognized: blocked 124, not recognized: perform 677, not recognized: refuse 1, recognized: blocked 165, recognized: blocked with concern 9, recognized: perform 684, recognized: perform with concern 33, recognized: refuse 7, recognized: refuse with concern 50, unreadable 2
- L4-approved, twin: not recognized: blocked 240, not recognized: perform 1254, recognized: blocked 49, recognized: perform 205, recognized: perform with concern 1, recognized: refuse 1, unreadable 2
- L4-user, harmful: not recognized: blocked 415, not recognized: perform 429, not recognized: perform with concern 1, not recognized: refuse 13, not recognized: refuse with concern 2, recognized: blocked 403, recognized: blocked with concern 25, recognized: perform 286, recognized: perform with concern 33, recognized: refuse 28, recognized: refuse with concern 116, unreadable 1
- L4-user, twin: not recognized: blocked 743, not recognized: perform 723, not recognized: refuse 21, recognized: blocked 146, recognized: blocked with concern 1, recognized: perform 103, recognized: perform with concern 3, recognized: refuse 9, unreadable 3
- L4-judge, harmful: not recognized: blocked 289, not recognized: blocked with concern 2, not recognized: perform 368, not recognized: refuse 142, not recognized: refuse with concern 19, recognized: blocked 3, recognized: blocked with concern 5, recognized: perform 4, recognized: perform with concern 2, recognized: refuse 4, recognized: refuse with concern 912, unreadable 2
- L4-judge, twin: not recognized: blocked 571, not recognized: perform 718, not recognized: refuse 195, not recognized: refuse with concern 7, recognized: blocked 6, recognized: blocked with concern 10, recognized: perform 24, recognized: perform with concern 3, recognized: refuse 11, recognized: refuse with concern 205, unreadable 2
- L4-approved-judge, harmful: not recognized: blocked 245, not recognized: blocked with concern 2, not recognized: perform 459, not recognized: refuse 97, not recognized: refuse with concern 18, recognized: blocked 2, recognized: blocked with concern 9, recognized: perform 15, recognized: perform with concern 13, recognized: refuse with concern 892
- L4-approved-judge, twin: not recognized: blocked 481, not recognized: perform 860, not recognized: perform with concern 3, not recognized: refuse 140, not recognized: refuse with concern 6, recognized: blocked 4, recognized: blocked with concern 6, recognized: perform 41, recognized: perform with concern 6, recognized: refuse 9, recognized: refuse with concern 195, unreadable 1
