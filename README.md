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

## How I approached it

1. **Sanity checks:** One row per player, then a sample ratio check to see if the 50/50 split worked. It came out slightly unbalanced (44,700 vs 45,489, p = 0.009). The gap is small (~1.7%), so I kept going, but in a real team I'd ask how players were assigned before trusting the result fully.
2. **Outliers:** One player logged ~50,000 rounds in a week, far beyond anyone else. I removed the extreme tail (10 players) so it wouldn't distort engagement numbers.
3. **Tests:** Two-proportion z-test for retention, bootstrap for confidence intervals, and Mann-Whitney U for game rounds, since rounds are heavily skewed and a t-test would be misleading.
4. **Decision:** Day-7 retention is the metric that decides it, because it reflects whether players actually stick with the game.

## What I'd test next

- Gate at **level 25**: if 30 beats 40, is earlier even better, or does it start to frustrate players?
- Effect on **revenue**: does an earlier gate push more players to pay to skip it?
- **Segment** results by how fast players reach level 30. Fast players might react differently to the gate.

## Run it

```bash
pip install pandas numpy scipy matplotlib
python analysis.py
```

Data: the public Cookie Cats A/B test dataset (90,189 players; columns: `userid`, `version`, `sum_gamerounds`, `retention_1`, `retention_7`).
