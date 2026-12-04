# Cookie Cats A/B Test: Where Should the First Gate Go?

Cookie Cats is a mobile puzzle game. At certain levels, players hit a **gate**: they either wait a while or pay to keep playing. The team tested moving the first gate from **level 30 to level 40**, splitting ~90k new players between the two versions.

**Question:** Does a later gate keep more players coming back?

## Result

**Keep the gate at level 30.** Moving it to level 40 lowered day-7 retention by 0.82 percentage points (19.0% → 18.2%), about a 4% relative drop. The result is statistically significant.

| Metric | Gate 30 | Gate 40 | Difference | p-value |
|---|---|---|---|---|
| Day-1 retention | 44.8% | 44.2% | +0.59 pp | 0.073 (not significant) |
| Day-7 retention | 19.0% | 18.2% | **+0.82 pp** | **0.0016** |
| Median game rounds | 17 | 16 | | 0.050 |

![Retention by group](figures/retention_by_group.png)

The bootstrap shows the day-7 difference stays above zero in 99.9% of resamples (95% CI: +0.32 to +1.33 pp):

![Bootstrap difference](figures/bootstrap_difference.png)

## Why would an earlier gate keep more players?

My reading: the gate is a forced break. Hitting it at level 30 stops players before they burn out on the game, so they come back the next day wanting more. Pushing it to level 40 lets them binge longer, and some lose interest before the week is over. The short-term effect is small (day-1 barely moves), but the long-term one is real, which is the one that matters for a game meant to be played for years.

## Who does the gate actually affect?

Splitting players by how much they played tells a clearer story:

| Segment | Players | Gate 30 | Gate 40 | Difference | p-value |
|---|---|---|---|---|---|
| Casual (<30 rounds) | 56,920 | 4.3% | 3.9% | +0.33 pp | 0.049 |
| **Mid (30-99 rounds)** | 20,753 | 27.8% | 25.7% | **+2.17 pp** | **<0.001** |
| Engaged (100+ rounds) | 12,506 | 71.1% | 71.0% | +0.10 pp | 0.91 |

![Retention by segment](figures/retention_by_segment.png)

The gap comes almost entirely from **mid-level players**, the ones who play long enough to reach the gate area but aren't hooked yet. Highly engaged players come back either way. That fits the "forced break" idea: the gate matters most for players who are still deciding whether the game is for them.

*Caveat:* rounds played is measured after players were assigned to a group, so the gate itself can move players between segments. I use this to explore where the effect comes from, not to make the decision.

## Was the test big enough?

With ~45k players per group, the smallest day-7 change this test could reliably detect (5% significance, 80% power) is **0.73 pp**. The observed effect (0.82 pp) is just above that, so the test was big enough, but not by much.

This also explains day-1: its 0.59 pp gap is below the detectable range, so "not significant" there means "this test couldn't tell", not "there's no effect". Detecting a 0.5 pp change reliably would need ~97k players per group.

## How I approached it

1. **Sanity checks:** One row per player, then a sample ratio check to see if the 50/50 split worked. It came out slightly unbalanced (44,700 vs 45,489, p = 0.009). The gap is small (~1.7%), so I kept going, but in a real team I'd ask how players were assigned before trusting the result fully.
2. **Outliers:** One player logged ~50,000 rounds in a week, far beyond anyone else. I removed the extreme tail (10 players) so it wouldn't distort engagement numbers.
3. **Tests:** Two-proportion z-test for retention, bootstrap for confidence intervals, and Mann-Whitney U for game rounds, since rounds are heavily skewed and a t-test would be misleading.
4. **Segments and power:** Checked which players drive the effect and whether the sample was large enough to trust it.
5. **Decision:** Day-7 retention is the metric that decides it, because it reflects whether players actually stick with the game.

## What I'd test next

- Gate at **level 25**: if 30 beats 40, is earlier even better, or does it start to frustrate players?
- Effect on **revenue**: does an earlier gate push more players to pay to skip it? (Not in this dataset.)
- A **softer gate** for mid-level players, since they're the group the gate affects most.

## Run it

```bash
pip install pandas numpy scipy matplotlib
python analysis.py
```

Data: the public Cookie Cats A/B test dataset (90,189 players; columns: `userid`, `version`, `sum_gamerounds`, `retention_1`, `retention_7`).
