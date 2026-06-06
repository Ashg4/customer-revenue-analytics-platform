# %% [markdown]
# # Revenue Analysis — Trends, A/B Test & Regional Breakdown
# **Customer Revenue Analytics Platform**
#
# This notebook covers:
# 1. Monthly revenue trend with MoM growth
# 2. Revenue by acquisition channel
# 3. A/B test analysis (checkout flow) with statistical significance
# 4. Regional revenue breakdown

# %% [markdown]
# ## 1. Setup & Data

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from scipy import stats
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
completed = orders[orders["order_status"] == "Completed"].copy()
completed["month"] = completed["order_date"].dt.to_period("M")

print(f"Completed orders: {len(completed):,}  |  Total revenue: R${completed['net_revenue'].sum():,.2f}")

# %% [markdown]
# ## 2. Monthly Revenue Trend

# %%
monthly = (
    completed.groupby("month")
    .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"),
         customers=("customer_id", "nunique"))
    .reset_index()
)
monthly["month_str"] = monthly["month"].astype(str)
monthly["mom_growth"] = monthly["revenue"].pct_change() * 100

print(monthly[["month_str", "revenue", "orders", "customers", "mom_growth"]].to_string(index=False))

fig, ax1 = plt.subplots(figsize=(11, 4))
ax2 = ax1.twinx()

ax1.bar(monthly["month_str"], monthly["revenue"], color="#7c5cfc", alpha=0.7, label="Revenue")
ax2.plot(monthly["month_str"], monthly["mom_growth"], color="#00d4ff",
         marker="o", linewidth=2, label="MoM Growth %")
ax2.axhline(0, color="#5a7194", linestyle="--", linewidth=0.8)

ax1.set_ylabel("Net Revenue (R$)")
ax2.set_ylabel("MoM Growth (%)")
ax1.set_title("Monthly Revenue & Growth Rate", fontsize=13, pad=12)
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"R${x:,.0f}"))
ax1.tick_params(axis="x", rotation=20)

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
plt.tight_layout()
plt.savefig("../screenshots/monthly_revenue_trend.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 3. Revenue by Acquisition Channel

# %%
channel_rev = (
    completed.merge(customers[["customer_id", "acquisition_channel"]], on="customer_id", how="left")
    .groupby("acquisition_channel")
    .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"),
         customers=("customer_id", "nunique"), aov=("net_revenue", "mean"))
    .sort_values("revenue", ascending=True)
)
channel_rev["revenue_share"] = channel_rev["revenue"] / channel_rev["revenue"].sum() * 100
print(channel_rev.round(2))

fig, ax = plt.subplots(figsize=(9, 4))
bars = ax.barh(channel_rev.index, channel_rev["revenue"], color="#7c5cfc", alpha=0.8, height=0.5)
ax.set_xlabel("Net Revenue (R$)")
ax.set_title("Revenue by Acquisition Channel", fontsize=13, pad=12)
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"R${x:,.0f}"))
ax.bar_label(bars, labels=[f"R${v:,.0f}" for v in channel_rev["revenue"]], padding=6, color="#e2e8f0")
ax.grid(axis="x")
plt.tight_layout()
plt.savefig("../screenshots/channel_revenue.png", dpi=150, bbox_inches="tight")
plt.show()

# %% [markdown]
# ## 4. A/B Test Analysis — Checkout Flow

# %%
ab = completed[completed["ab_variant"].isin(["A", "B"])].copy()

ab_summary = (
    ab.groupby("ab_variant")
    .agg(
        orders=("order_id", "count"),
        customers=("customer_id", "nunique"),
        total_revenue=("net_revenue", "sum"),
        aov=("net_revenue", "mean"),
    )
    .assign(conversion_rate=lambda d: d["orders"] / d["customers"])
)
print("\nA/B Test Summary:")
print(ab_summary.round(4))

# Statistical significance: two-proportion z-test on conversion rate
control = ab[ab["ab_variant"] == "A"]
variant = ab[ab["ab_variant"] == "B"]

n_a = ab_summary.loc["A", "customers"]
n_b = ab_summary.loc["B", "customers"]
conv_a = ab_summary.loc["A", "conversion_rate"]
conv_b = ab_summary.loc["B", "conversion_rate"]

p_pool = (conv_a * n_a + conv_b * n_b) / (n_a + n_b)
se = np.sqrt(p_pool * (1 - p_pool) * (1/n_a + 1/n_b))
z = (conv_b - conv_a) / se
p_value = 2 * (1 - stats.norm.cdf(abs(z)))

print(f"\nConversion Rate A: {conv_a:.4f} ({conv_a*100:.2f}%)")
print(f"Conversion Rate B: {conv_b:.4f} ({conv_b*100:.2f}%)")
print(f"Relative lift:     {(conv_b - conv_a)/conv_a*100:.1f}%")
print(f"Z-score: {z:.3f}  |  p-value: {p_value:.4f}  |  Significant: {p_value < 0.05}")

# AOV t-test
t_stat, p_aov = stats.ttest_ind(
    control["net_revenue"].values,
    variant["net_revenue"].values,
    equal_var=False
)
print(f"\nAOV A: R${ab_summary.loc['A','aov']:.2f}  |  AOV B: R${ab_summary.loc['B','aov']:.2f}")
print(f"AOV t-test p-value: {p_aov:.4f}  |  Significant: {p_aov < 0.05}")

# %% [markdown]
# ## 5. Regional Revenue Breakdown

# %%
regional = (
    completed.groupby("region")
    .agg(revenue=("net_revenue", "sum"), orders=("order_id", "count"),
         customers=("customer_id", "nunique"), aov=("net_revenue", "mean"))
    .sort_values("revenue", ascending=False)
)
regional["revenue_share"] = (regional["revenue"] / regional["revenue"].sum() * 100).round(1)
print("\nRegional Revenue:")
print(regional.round(2))

fig, ax = plt.subplots(figsize=(8, 4))
colors = ["#7c5cfc" if i < 2 else "#1e3050" for i in range(len(regional))]
bars = ax.bar(regional.index, regional["revenue"], color=colors, width=0.5)
ax.set_ylabel("Net Revenue (R$)")
ax.set_title("Revenue by Region", fontsize=13, pad=12)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"R${x:,.0f}"))
ax.bar_label(bars, labels=[f"{v:.1f}%" for v in regional["revenue_share"]], padding=4, color="#e2e8f0")
ax.grid(axis="y")
plt.tight_layout()
plt.savefig("../screenshots/regional_revenue.png", dpi=150, bbox_inches="tight")
plt.show()
