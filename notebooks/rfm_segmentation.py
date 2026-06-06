# %% [markdown]
# # RFM Customer Segmentation
# **Customer Revenue Analytics Platform**
#
# This notebook covers:
# 1. Run ETL pipeline and load clean data
# 2. Compute RFM scores for all customers
# 3. Visualize segment distribution and revenue share
# 4. Profile each segment (recency, frequency, monetary)
# 5. Export segment assignments for Tableau

# %% [markdown]
# ## 1. Setup & ETL

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import warnings
warnings.filterwarnings("ignore")

import sys
sys.path.append("..")
from src.etl import run_etl_pipeline
from src.rfm import RFMScorer

plt.rcParams.update({
    "figure.facecolor": "#0d1320",
    "axes.facecolor": "#0d1320",
    "axes.edgecolor": "#1a2540",
    "axes.labelcolor": "#a0b4cc",
    "xtick.color": "#5a7194",
    "ytick.color": "#5a7194",
    "text.color": "#e2e8f0",
    "grid.color": "#1a2540",
    "grid.linestyle": "--",
    "grid.alpha": 0.6,
})

SEGMENT_COLORS = {
    "Champions": "#7c5cfc",
    "Loyal":     "#00d4ff",
    "At Risk":   "#fbbf24",
    "Churned":   "#ff2d55",
}

# %%
customers, orders, _ = run_etl_pipeline()
print(f"Customers: {len(customers):,} | Orders: {len(orders):,}")

# %% [markdown]
# ## 2. RFM Scoring

# %%
scorer = RFMScorer()
rfm = scorer.fit_transform(orders)

print(f"Scored {len(rfm)} customers")
rfm[["customer_id", "recency_days", "frequency", "monetary_value", "rfm_score", "segment"]].head(10)

# %% [markdown]
# ## 3. Segment Distribution & Revenue Share

# %%
summary = scorer.segment_summary(rfm)
print(summary)

# Pie — customer count
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

segment_order = ["Champions", "Loyal", "At Risk", "Churned"]
counts = summary.reindex(segment_order)["customer_count"]
colors = [SEGMENT_COLORS[s] for s in segment_order]

axes[0].pie(counts, labels=segment_order, colors=colors, autopct="%1.0f%%",
            startangle=90, pctdistance=0.75,
            wedgeprops={"linewidth": 1.5, "edgecolor": "#0d1320"})
axes[0].set_title("Customer Count by Segment", pad=12)

# Bar — revenue share
rev_share = summary.reindex(segment_order)["revenue_share_pct"]
bars = axes[1].bar(segment_order, rev_share, color=colors, width=0.5)
axes[1].set_ylabel("Revenue Share (%)")
axes[1].set_title("Revenue Share by Segment", pad=12)
axes[1].bar_label(bars, fmt="%.1f%%", padding=4, color="#e2e8f0")
axes[1].grid(axis="y")

plt.suptitle("RFM Segmentation Overview", fontsize=14, y=1.01)
plt.tight_layout()
plt.savefig("../screenshots/customer_segments.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 4. Segment Profiles — Box Plots

# %%
rfm_merged = rfm.copy()

fig, axes = plt.subplots(1, 3, figsize=(14, 5))
metrics = [
    ("recency_days",   "Recency (Days Since Last Order)", True),
    ("frequency",      "Frequency (Orders)", False),
    ("monetary_value", "Monetary Value (R$)", False),
]

for ax, (col, label, invert) in zip(axes, metrics):
    data_by_seg = [rfm_merged[rfm_merged["segment"] == seg][col].values for seg in segment_order]
    bp = ax.boxplot(data_by_seg, labels=segment_order, patch_artist=True, notch=False)
    for patch, seg in zip(bp["boxes"], segment_order):
        patch.set_facecolor(SEGMENT_COLORS[seg])
        patch.set_alpha(0.7)
    ax.set_title(label, pad=10)
    ax.tick_params(axis="x", rotation=15)
    ax.grid(axis="y")

plt.suptitle("RFM Metric Distribution by Segment", fontsize=13, y=1.02)
plt.tight_layout()
plt.savefig("../screenshots/rfm_segment_profiles.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 5. RFM Score Heatmap (R vs F)

# %%
pivot = rfm.groupby(["r_score", "f_score"])["monetary_value"].mean().unstack(fill_value=0)

fig, ax = plt.subplots(figsize=(8, 5))
sns.heatmap(pivot, annot=True, fmt=".0f", cmap="Blues",
            linewidths=0.5, linecolor="#0d1320", ax=ax,
            cbar_kws={"label": "Avg Monetary Value (R$)"})
ax.set_xlabel("Frequency Score (1=Low, 5=High)")
ax.set_ylabel("Recency Score (1=Low, 5=High)")
ax.set_title("Average Monetary Value — Recency × Frequency Grid", pad=12)
plt.tight_layout()
plt.savefig("../screenshots/rfm_heatmap.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 6. Export for Tableau

# %%
export = rfm.merge(customers[["customer_id", "acquisition_channel", "region", "acquisition_date"]], on="customer_id", how="left")
export.to_csv("../data/rfm_scores.csv", index=False)
print(f"Exported {len(export)} rows to data/rfm_scores.csv")
