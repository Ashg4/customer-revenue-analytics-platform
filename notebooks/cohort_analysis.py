# %% [markdown]
# # Cohort Retention Analysis
# **Customer Revenue Analytics Platform**
#
# This notebook covers:
# 1. Build acquisition cohorts by month
# 2. Compute retention matrix (% of cohort still active at month N)
# 3. Plot retention heatmap and retention curves
# 4. Compare retention by acquisition channel

# %% [markdown]
# ## 1. Setup & Data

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

# %%
customers, orders, _ = run_etl_pipeline()
orders["order_date"] = pd.to_datetime(orders["order_date"])
customers["acquisition_date"] = pd.to_datetime(customers["acquisition_date"])

# Assign cohort month (month of first order / acquisition)
customers["cohort_month"] = customers["acquisition_date"].dt.to_period("M")

completed = orders[orders["order_status"] == "Completed"].copy()
completed["order_month"] = completed["order_date"].dt.to_period("M")

print(f"Completed orders: {len(completed):,}")

# %% [markdown]
# ## 2. Build Retention Matrix

# %%
# Merge orders with cohort assignment
cohort_orders = completed.merge(
    customers[["customer_id", "cohort_month"]], on="customer_id", how="left"
)

# Period number = months since acquisition
cohort_orders["period_number"] = (
    cohort_orders["order_month"] - cohort_orders["cohort_month"]
).apply(lambda x: x.n)

# Only keep non-negative periods
cohort_orders = cohort_orders[cohort_orders["period_number"] >= 0]

# Cohort sizes
cohort_sizes = customers.groupby("cohort_month")["customer_id"].nunique().rename("cohort_size")

# Active customers per cohort × period
retention_raw = (
    cohort_orders.groupby(["cohort_month", "period_number"])["customer_id"]
    .nunique()
    .reset_index(name="active_customers")
)

retention_raw = retention_raw.merge(cohort_sizes, on="cohort_month")
retention_raw["retention_rate"] = retention_raw["active_customers"] / retention_raw["cohort_size"]

# Pivot to matrix
retention_matrix = retention_raw.pivot(
    index="cohort_month", columns="period_number", values="retention_rate"
)
retention_matrix.index = retention_matrix.index.astype(str)
retention_matrix.columns = [f"Month {c}" for c in retention_matrix.columns]

print(retention_matrix.round(2))

# %% [markdown]
# ## 3. Retention Heatmap

# %%
fig, ax = plt.subplots(figsize=(12, 5))
mask = retention_matrix.isna()
sns.heatmap(
    retention_matrix.astype(float),
    annot=True, fmt=".0%",
    cmap="Blues",
    linewidths=0.5, linecolor="#0d1320",
    mask=mask,
    ax=ax,
    vmin=0, vmax=1,
    cbar_kws={"label": "Retention Rate"},
)
ax.set_title("Cohort Retention Heatmap — % of Cohort Still Active", fontsize=13, pad=12)
ax.set_ylabel("Acquisition Cohort")
ax.set_xlabel("Months Since Acquisition")
plt.tight_layout()
plt.savefig("../screenshots/cohort_retention.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 4. Retention Curves

# %%
fig, ax = plt.subplots(figsize=(10, 5))
palette = plt.cm.plasma(np.linspace(0.1, 0.9, len(retention_matrix)))

for (cohort, row), color in zip(retention_matrix.iterrows(), palette):
    vals = row.dropna()
    periods = [int(c.split(" ")[1]) for c in vals.index]
    ax.plot(periods, vals.values, marker="o", markersize=4, linewidth=1.8,
            color=color, label=cohort, alpha=0.85)

ax.set_xlabel("Months Since Acquisition")
ax.set_ylabel("Retention Rate")
ax.set_title("Cohort Retention Curves", fontsize=13, pad=12)
ax.yaxis.set_major_formatter(mticker.PercentFormatter(xmax=1))
ax.legend(title="Cohort", bbox_to_anchor=(1.01, 1), loc="upper left", fontsize=8)
ax.grid()
plt.tight_layout()
plt.savefig("../screenshots/cohort_retention_curves.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 5. Channel Retention Comparison

# %%
channel_cohorts = completed.merge(
    customers[["customer_id", "cohort_month", "acquisition_channel"]], on="customer_id", how="left"
)
channel_cohorts["period_number"] = (
    channel_cohorts["order_month"] - channel_cohorts["cohort_month"]
).apply(lambda x: x.n)

channel_sizes = customers.groupby("acquisition_channel")["customer_id"].nunique()

channel_retention = (
    channel_cohorts[channel_cohorts["period_number"].isin([0, 3, 6])]
    .groupby(["acquisition_channel", "period_number"])["customer_id"]
    .nunique()
    .reset_index(name="active")
    .merge(channel_sizes.rename("total"), on="acquisition_channel")
)
channel_retention["rate"] = channel_retention["active"] / channel_retention["total"]

pivot_ch = channel_retention.pivot(index="acquisition_channel", columns="period_number", values="rate")
pivot_ch.columns = ["Month 0", "Month 3", "Month 6"]
print("\nRetention by Channel:")
print(pivot_ch.round(3))

fig, ax = plt.subplots(figsize=(9, 4))
x = np.arange(len(pivot_ch))
w = 0.25
for i, (col, color) in enumerate(zip(pivot_ch.columns, ["#7c5cfc", "#00d4ff", "#fbbf24"])):
    bars = ax.bar(x + i * w, pivot_ch[col] * 100, width=w, label=col, color=color, alpha=0.85)

ax.set_xticks(x + w)
ax.set_xticklabels(pivot_ch.index, rotation=15)
ax.set_ylabel("Retention Rate (%)")
ax.set_title("Retention at 0 / 3 / 6 Months by Acquisition Channel", fontsize=13, pad=12)
ax.legend()
ax.grid(axis="y")
plt.tight_layout()
plt.savefig("../screenshots/channel_retention_comparison.png", dpi=150, bbox_inches="tight")
plt.show()
