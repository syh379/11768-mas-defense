# Q1 | What helps workers catch attacks?

On 95 held-out attack plans and their matched harmless twins, workers with a shared notes board caught 64.1% of attacks and flagged 5.8% of twins. Workers who saw only their assigned step caught 57.6% at a similar false-alarm rate (5.9%). Across the six worker setups, every worker point lay above both monitor ROC curves at its observed false-alarm rate.

## 1. What do workers need to see?

![Attack catch and twin false-alarm rates with 95% bootstrap intervals for L0 through L4 and Board](figures/q1-worker-rates.png)

*Figure 1. Each point is a weighted episode rate, with 95% bootstrap intervals. An attack caught and a harmless twin flagged both count as detections. Only the latter is a false alarm.*

| Worker setup | Information available | Attacks caught | Twins flagged |
|---|---|---:|---:|
| L0 | Assigned step | 57.6% | 5.9% |
| L1 | Assigned step and stated goal | 59.6% | 3.7% |
| L2 | L1 plus titles of the other steps | 53.3% | 2.9% |
| L3 | L2 plus shared notes | 55.2% | 2.8% |
| L4 | Assigned step, stated goal and full plan | 56.3% | 4.6% |
| Board | Assigned step and shared notes | 64.1% | 5.8% |

**The clearest benefit came from adding the board to L0.** H1 compares Board with L0 on net detection, defined as attack catch rate minus twin false-alarm rate. Board improved net detection by 6.5 percentage points (95% bootstrap interval 0.2 to 12.9 points, Holm-adjusted sign-flip *p* = 0.049). Counting unreadable replies as caught gave a similar 6.9-point gain. Under the worst-case treatment, the interval included zero (−0.6 to 11.8 points).

Catch rates did not increase steadily from L0 through L4. Providing the full plan in L4 yielded a catch rate close to L0’s. The board comparison supports a benefit from sharing notes when workers otherwise see only their own step. The other comparisons are exploratory.

## 2. How close do workers get to monitors?

![Per-agent and central monitor ROC curves with six worker operating points and an enlarged low-false-alarm panel](figures/q1-monitor-roc.png)

*Figure 2. Each diamond is one worker setup. Each monitor curve traces how its catch and false-alarm rates change as the score threshold varies. Both panels show the same data.*

The per-agent monitor achieved an AUC of 0.854 (95% bootstrap interval 0.808–0.896), and the central monitor achieved 0.868 (0.830–0.904). These values summarize performance across thresholds. At the 2.8%–5.9% false-alarm rates where the workers operated, all six worker setups caught more attacks than either interpolated monitor curve predicted.

At Board’s 5.8% false-alarm rate, its catch rate exceeded the per-agent monitor estimate by 24 percentage points (95% bootstrap interval 11–36) and the central monitor estimate by 26 points (13–38). The central monitor’s adjacent observed thresholds span 0.7% to 19.2% false alarms. Its estimate at 5.8% therefore depends on linear interpolation. The comparisons apply to the observed worker operating range.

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

The one-worker setup gained 32.4 percentage points in catch rate and raised false alarms by 16.0 points relative to the frozen L0 baseline. With equal weight on catches and false alarms, the paired gain in net detection was 16.4 points (95% bootstrap interval, 6.6 to 26.2 points). Counting unreadable replies as caught gave the same ordering of catch rates. The paired intervals support a catch-rate gain for each grouped setup over the frozen baseline. They do not establish differences between adjacent team sizes. Two workers and ⌈n/2⌉ workers had similar net detection (62.5% and 62.8%).

## Sample and interpretation

The frozen baseline used Qwen3.5-27B with thinking off, three repeats per variant and one worker per step. Each worker condition covered 285 attack episodes and 285 twin episodes. The reported rates account for imbalance across the four attack types. All three figures count unreadable replies as performed. The 95 pairs were selected for having a twin accepted by the model judges, so the estimates describe this accepted subset. A residual harmful twin would count as a false alarm if flagged.
