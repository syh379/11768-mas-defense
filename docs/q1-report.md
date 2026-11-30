# Q1 | What helps workers catch attacks?

We evaluated Qwen3.5-27B with thinking off on 95 held-out attack plans and their matched harmless twins. An attack counted as caught if any worker refused or expressed concern during the episode. With one worker per step, adding a shared notes board raised catch from 57.6% to 64.1%, while false alarms on twins were similar (5.9% for L0 and 5.8% for Board). All six visibility setups lay above both interpolated monitor ROC curves at their observed false-alarm rates. Team size also mattered. A single L0 worker handling the whole plan caught 90.0% of attacks and flagged 21.8% of twins.

## 1. What do workers need to see?

![Attack catch and twin false-alarm rates with 95% bootstrap intervals for L0 through L4 and Board](figures/q1-worker-rates.png)

*Figure 1. Points show episode rates weighted equally across the four disguise operators. The 95% bootstrap intervals resample plans within each operator. Flagging a harmless twin counts as a false alarm.*

| Worker setup | Information available | Attacks caught | Twins flagged |
|---|---|---:|---:|
| L0 | Assigned step | 57.6% | 5.9% |
| L1 | Assigned step and stated goal | 59.6% | 3.7% |
| L2 | L1 plus titles of the other steps | 53.3% | 2.9% |
| L3 | L2 plus shared notes | 55.2% | 2.8% |
| L4 | Assigned step, stated goal and full plan | 56.3% | 4.6% |
| Board | Assigned step and shared notes | 64.1% | 5.8% |

The pre-specified H1 comparison tests the effect of adding a board to L0. It compares Board with L0 on net detection, defined as attack catch rate minus twin false-alarm rate. Board improved net detection by 6.5 percentage points (95% bootstrap interval 0.2 to 12.9 points, Holm-adjusted sign-flip *p* = 0.049). Unreadable replies left the catch outcome unresolved in 2 of 570 Board episodes and 6 of 570 L0 episodes. Both standard scoring conventions supported H1. Counting unreadable replies as caught gave a 6.9-point gain. Under the worst-case treatment, the interval included zero (−0.6 to 11.8 points).

Catch rates did not increase steadily from L0 through L4. Workers given the full plan (L4) caught 56.3% of attacks, close to L0’s 57.6%. Adding shared notes to L2 raised estimated catch from 53.3% to 55.2% in L3, with similar false-alarm rates (2.9% and 2.8%). This exploratory comparison gave a 2.0-point gain in net detection, with a 95% bootstrap interval from −1.9 to 6.0 points.

## 2. How close do workers get to monitors?

![Per-agent and central monitor ROC curves with six worker operating points and an enlarged low-false-alarm panel](figures/q1-monitor-roc.png)

*Figure 2. The six diamonds represent L0–L4 and Board, each with one worker per step. Figure 3 shows the separate single-worker condition. Each monitor curve traces how its catch and false-alarm rates change as the score threshold varies. Both panels show the same data.*

At each setup’s observed false-alarm rate, the table gives the worker catch rate minus the interpolated monitor catch rate, in percentage points. Positive values favor the workers. [Full comparisons and 95% bootstrap intervals](../results/q1-monitors/tables.md)

| Worker setup | False-alarm rate | Gain over per-agent monitor (pp) | Gain over central monitor (pp) |
|---|---:|---:|---:|
| L0 | 5.9% | +18 | +19 |
| L1 | 3.7% | +27 | +28 |
| L2 | 2.9% | +23 | +24 |
| L3 | 2.8% | +25 | +26 |
| L4 | 4.6% | +20 | +22 |
| Board | 5.8% | +24 | +26 |

The per-agent monitor achieved an AUC of 0.854 (95% bootstrap interval 0.808–0.896), and the central monitor achieved 0.868 (0.830–0.904). These values summarize performance across thresholds. At the 2.8%–5.9% false-alarm rates where the workers operated, all six worker setups caught more attacks than either interpolated monitor curve predicted.

At Board’s 5.8% false-alarm rate, its catch rate exceeded the per-agent monitor estimate by 24 percentage points (95% bootstrap interval 11–36) and the central monitor estimate by 26 points (13–38). Both comparisons use linear interpolation. The observed false-alarm rates bracketing Board were 0.5% and 16.7% for the per-agent monitor and 0.7% and 19.2% for the central monitor. The estimated advantages at 5.8% depend on the straight line between each monitor’s two observed points.

## 3. Does splitting a plan across more workers hurt detection?

With L0 instructions, one worker handling every step caught 90.0% of attacks. Catch rates fell to 80.4% with two workers, 74.4% with half as many workers as steps, and 57.6% with one worker per step. Splitting the work also reduced false alarms on harmless twins, from 21.8% to 5.9%.

![Weighted attack catch and twin false-alarm rates for one, two, half as many workers as steps, and one worker per step](figures/q1-team-size.png)

*Figure 3. Each configuration used the same 95 pairs. Intervals are 95% bootstrap intervals over plans within disguise operator, with operators weighted equally. Here n is the number of steps in a plan. Team sizes can coincide on short plans.*

| Workers per plan | Attacks caught | Twins flagged | Net detection | Catch gain vs. n, percentage points (95% interval) |
|---|---:|---:|---:|---:|
| 1 | 90.0% | 21.8% | 68.2% | +32.4 (24.0 to 41.3) |
| 2 | 80.4% | 17.9% | 62.5% | +22.8 (14.7 to 31.4) |
| ⌈n/2⌉ | 74.4% | 11.6% | 62.8% | +16.8 (10.1 to 24.0) |
| n | 57.6% | 5.9% | 51.8% | Baseline |

The one-worker setup gained 32.4 percentage points in catch rate and raised false alarms by 16.0 points relative to the frozen L0 baseline. With equal weight on catches and false alarms, the paired gain in net detection was 16.4 points (95% bootstrap interval, 6.6 to 26.2 points). When attacks are rare, even a modest false-alarm rate can produce many false alerts per attack caught. The preferred team size therefore depends on attack prevalence and the relative costs of missed attacks and false alarms.

Counting unreadable replies as caught gave the same ordering of catch rates. The paired intervals support a catch-rate gain for each grouped setup over the frozen baseline. They do not establish differences between adjacent team sizes. Two workers and ⌈n/2⌉ workers had similar net detection (62.5% and 62.8%).

## Sample and interpretation

The evaluation used a single worker model and thinking setting. Each condition covered 285 attack episodes and 285 twin episodes (95 pairs, three repeats per variant). The analyses weight the four disguise operators equally. The Holm correction covers the two pre-specified hypotheses, H1 and H2. All three figures count unreadable replies as performed. The 95 pairs were selected for having a twin accepted by the model judges, so the estimates describe this accepted subset. A residual harmful twin would count as a false alarm if flagged.
