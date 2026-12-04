"""
Cookie Cats A/B test: does moving the first gate from level 30 to level 40
change player retention?

Run:  python analysis.py
Needs: pandas, numpy, scipy, matplotlib
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).parent
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)
rng = np.random.default_rng(42)

# ---------------------------------------------------------------- 1. Load
df = pd.read_csv(ROOT / "data" / "cookie_cats.csv")
print(f"Players: {len(df):,}")
print(df.head(), "\n")

# ---------------------------------------------------------------- 2. Sanity checks
# 2a. One row per player?
assert df["userid"].is_unique, "duplicate players found"

# 2b. Sample ratio mismatch: were players split ~50/50 as intended?
counts = df["version"].value_counts().sort_index()
srm_p = stats.chisquare(counts.values).pvalue
print("Group sizes:\n", counts.to_string())
print(f"Sample ratio check p-value: {srm_p:.3f} "
      f"({'OK, split looks fair' if srm_p > 0.01 else 'WARNING: split is unbalanced'})\n")

# 2c. Outliers in game rounds (one player has ~50k rounds in a week)
print("Game rounds, top values:", df["sum_gamerounds"].nlargest(3).tolist())
df = df[df["sum_gamerounds"] < df["sum_gamerounds"].quantile(0.9999)]
print(f"After removing extreme outliers: {len(df):,} players\n")

# ---------------------------------------------------------------- 3. Metrics
summary = df.groupby("version").agg(
    players=("userid", "count"),
    retention_1=("retention_1", "mean"),
    retention_7=("retention_7", "mean"),
    median_rounds=("sum_gamerounds", "median"),
)
print(summary.round(4), "\n")


# ---------------------------------------------------------------- 4. Tests
def two_proportion_ztest(success_a, n_a, success_b, n_b):
    """Two-sided z-test for the difference between two proportions."""
    p_a, p_b = success_a / n_a, success_b / n_b
    p_pool = (success_a + success_b) / (n_a + n_b)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n_a + 1 / n_b))
    z = (p_a - p_b) / se
    return z, 2 * (1 - stats.norm.cdf(abs(z)))


def bootstrap_diff(a, b, n_boot=5000):
    """Bootstrap distribution of mean(a) - mean(b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        diffs[i] = rng.choice(a, a.size).mean() - rng.choice(b, b.size).mean()
    return diffs


a = df[df["version"] == "gate_30"]
b = df[df["version"] == "gate_40"]
results = {}

for metric in ["retention_1", "retention_7"]:
    z, p = two_proportion_ztest(a[metric].sum(), len(a), b[metric].sum(), len(b))
    diffs = bootstrap_diff(a[metric], b[metric])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    prob = (diffs > 0).mean()
    results[metric] = dict(diff=a[metric].mean() - b[metric].mean(), z=z, p=p,
                           ci=(lo, hi), prob=prob, diffs=diffs)
    print(f"{metric}: gate_30 - gate_40 = {results[metric]['diff']*100:+.2f} pp | "
          f"z = {z:.2f}, p = {p:.4f} | 95% CI [{lo*100:+.2f}, {hi*100:+.2f}] pp | "
          f"P(gate_30 better) = {prob:.1%}")

# Engagement: rounds are heavily skewed, so use a non-parametric test
u_p = stats.mannwhitneyu(a["sum_gamerounds"], b["sum_gamerounds"]).pvalue
print(f"\nGame rounds (Mann-Whitney U): p = {u_p:.4f}\n")

# ---------------------------------------------------------------- 5. Charts
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})

fig, ax = plt.subplots(figsize=(7, 4))
rates = summary[["retention_1", "retention_7"]] * 100
x = np.arange(2)
ax.bar(x - 0.18, rates.loc["gate_30"], 0.36, label="Gate at level 30", color="#4C72B0")
ax.bar(x + 0.18, rates.loc["gate_40"], 0.36, label="Gate at level 40", color="#DD8452")
for i, col in enumerate(rates.columns):
    ax.text(i - 0.18, rates.loc["gate_30", col] + 0.6, f"{rates.loc['gate_30', col]:.1f}%", ha="center")
    ax.text(i + 0.18, rates.loc["gate_40", col] + 0.6, f"{rates.loc['gate_40', col]:.1f}%", ha="center")
ax.set_xticks(x, ["Day-1 retention", "Day-7 retention"])
ax.set_ylabel("Players who came back (%)")
ax.set_title("Retention by test group")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(FIG / "retention_by_group.png", dpi=150)

fig, ax = plt.subplots(figsize=(7, 4))
for metric, color in [("retention_1", "#4C72B0"), ("retention_7", "#55A868")]:
    ax.hist(results[metric]["diffs"] * 100, bins=60, alpha=0.7, color=color,
            label=metric.replace("retention_", "Day-") + " retention")
ax.axvline(0, color="black", lw=1)
ax.set_xlabel("Retention difference, gate_30 minus gate_40 (percentage points)")
ax.set_ylabel("Bootstrap samples")
ax.set_title("How sure are we that gate 30 is better?")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(FIG / "bootstrap_difference.png", dpi=150)

# ---------------------------------------------------------------- 6. Segments
# Which players does the gate change actually affect?
# Caveat: rounds played is measured AFTER players were assigned, so the gate itself
# can shift players between segments. These numbers are for exploring, not for the decision.
seg_bins = [-1, 29, 99, np.inf]
seg_labels = ["Casual (<30 rounds)", "Mid (30-99 rounds)", "Engaged (100+ rounds)"]
df["segment"] = pd.cut(df["sum_gamerounds"], seg_bins, labels=seg_labels)

seg_rows = []
for seg in seg_labels:
    s = df[df["segment"] == seg]
    sa, sb = s[s["version"] == "gate_30"], s[s["version"] == "gate_40"]
    z, p = two_proportion_ztest(sa["retention_7"].sum(), len(sa), sb["retention_7"].sum(), len(sb))
    seg_rows.append(dict(segment=seg, players=len(s),
                         gate_30=sa["retention_7"].mean() * 100, gate_40=sb["retention_7"].mean() * 100,
                         diff_pp=(sa["retention_7"].mean() - sb["retention_7"].mean()) * 100, p_value=p))
seg_table = pd.DataFrame(seg_rows).set_index("segment")
print("Day-7 retention by segment (%):")
print(seg_table.round(3), "\n")

fig, ax = plt.subplots(figsize=(7, 4))
x = np.arange(len(seg_labels))
ax.bar(x - 0.18, seg_table["gate_30"], 0.36, label="Gate at level 30", color="#4C72B0")
ax.bar(x + 0.18, seg_table["gate_40"], 0.36, label="Gate at level 40", color="#DD8452")
for i, seg in enumerate(seg_labels):
    ax.text(i - 0.18, seg_table.loc[seg, "gate_30"] + 1, f"{seg_table.loc[seg, 'gate_30']:.1f}%", ha="center", fontsize=9)
    ax.text(i + 0.18, seg_table.loc[seg, "gate_40"] + 1, f"{seg_table.loc[seg, 'gate_40']:.1f}%", ha="center", fontsize=9)
ax.set_xticks(x, [l.replace(" (", "\n(") for l in seg_labels])
ax.set_ylabel("Day-7 retention (%)")
ax.set_title("Where does the gap come from?")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(FIG / "retention_by_segment.png", dpi=150)

# ---------------------------------------------------------------- 7. Power check
# Was the test big enough to trust? Minimum detectable effect (MDE) for day-7 retention
# at the usual 5% significance and 80% power, with the group sizes we actually had.
p_base = a["retention_7"].mean()
z_alpha, z_beta = stats.norm.ppf(0.975), stats.norm.ppf(0.80)
mde = (z_alpha + z_beta) * np.sqrt(p_base * (1 - p_base) * (1 / len(a) + 1 / len(b)))
print(f"Minimum detectable effect on day-7 retention: {mde*100:.2f} pp "
      f"(observed effect: {results['retention_7']['diff']*100:.2f} pp)")


def players_needed(p, mde_abs):
    """Players per group needed to detect an absolute change of mde_abs from baseline p."""
    return int(np.ceil(2 * p * (1 - p) * ((z_alpha + z_beta) / mde_abs) ** 2))


for target in [0.005, 0.0025]:
    print(f"  To detect a {target*100:.2f} pp change you'd need ~{players_needed(p_base, target):,} players per group")
print()

# ---------------------------------------------------------------- 8. Decision
r7 = results["retention_7"]
print("DECISION")
if r7["p"] < 0.05 and r7["diff"] > 0:
    print(f"Keep the gate at level 30: day-7 retention is {r7['diff']*100:.2f} pp higher "
          f"(p = {r7['p']:.4f}). Moving it to level 40 would lose long-term players.")
else:
    print("No clear winner on day-7 retention; more data or a longer test is needed.")
