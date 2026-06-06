# Customer Revenue Analytics Platform

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL-336791?logo=postgresql&logoColor=white)
![Tableau](https://img.shields.io/badge/Tableau-Dashboard-E97627?logo=tableau&logoColor=white)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)

An end-to-end business intelligence solution for analyzing customer behavior, revenue performance, retention trends, and customer lifetime value. The platform automates ETL workflows, runs advanced SQL analytics, and surfaces executive-level insights through interactive Tableau dashboards.

---

## Business Problem

Organizations often possess customer transaction data but lack actionable insight into:

- Which customers are actually driving revenue vs. which are churning
- How retention rates change across acquisition cohorts
- What the true lifetime value of each customer segment is
- Where regional and channel revenue is trending

This platform transforms raw e-commerce transaction data into segmented, decision-ready analytics — replacing manual reporting with automated pipelines and interactive dashboards.

---

## Key Features

### Automated ETL Pipeline
Built in Python + Pandas, the pipeline handles missing values, duplicate records, data type normalization, and validation before loading into the analytics layer. Designed to run on a scheduled basis against fresh transaction exports.

### RFM Customer Segmentation
Customers are scored on Recency, Frequency, and Monetary Value to produce a composite RFM score (3–15) and classified into four actionable segments: Champions, Loyal, At Risk, and Churned. Segment boundaries are tunable.

### Cohort Retention Analysis
Month-of-acquisition cohorts tracked over 12 months to measure retention curves. Identifies which acquisition channels produce the highest long-term retention and surfaces cohorts with accelerating churn.

### Revenue Analytics Suite
SQL analyses include MoM revenue growth, customer lifetime value by segment, regional performance, and A/B test results with statistical significance testing.

### Interactive Tableau Dashboard
Five-tab dashboard covering Revenue Trends, Customer Segments, Regional Performance, Cohort Retention, and Customer LTV. See `/screenshots/` for previews.

---

## Business Impact

| Metric | Finding |
|---|---|
| Champion segment share of revenue | **Top 14% of customers generating ~48% of total revenue** |
| At-Risk segment size | **22% of customer base** identified before churning |
| A/B test result | Variant checkout flow improved conversion by **36%** (3.24% → 4.41%) |
| Average Order Value uplift | Variant AOV **+6.7%** vs. control (R$152.89 vs R$143.32) |
| Cohort retention gap | Top cohort retained **2.1×** longer than bottom cohort at 6 months |

---

## Project Structure

```
customer-revenue-analytics-platform/
│
├── README.md
├── requirements.txt
│
├── data/
│   ├── customers.csv               # Customer profiles with demographics and segment info
│   ├── orders.csv                  # Order-level data with channel, region, status
│   └── transactions.csv            # Line-item transaction records
│
├── sql/
│   ├── schema.sql                  # Database schema and table definitions
│   ├── retention_analysis.sql      # Cohort retention and churn metrics
│   ├── cohort_analysis.sql         # Acquisition cohort performance over time
│   ├── customer_ltv.sql            # Customer lifetime value calculations
│   └── revenue_growth.sql          # MoM/YoY revenue growth, window functions
│
├── notebooks/
│   ├── rfm_segmentation.py         # RFM scoring and segment classification
│   ├── cohort_analysis.py          # Cohort retention heatmaps and curves
│   └── revenue_analysis.py         # Revenue trends, A/B results, regional breakdown
│
├── src/
│   ├── etl.py                      # ETL pipeline: load, clean, validate, export
│   └── rfm.py                      # RFM scoring engine
│
├── tableau/
│   └── revenue_dashboard.twbx      # Tableau packaged workbook
│
├── screenshots/
│   ├── executive_dashboard.png
│   ├── cohort_retention.png
│   ├── customer_segments.png
│   └── regional_revenue.png
│
└── docs/
    └── architecture.png            # System architecture diagram
```

---

## Technical Stack

| Layer | Tools |
|---|---|
| Data processing & ETL | Python 3.10, Pandas, NumPy |
| Customer segmentation | RFM analysis (custom Python engine) |
| Database & analytics | SQL (PostgreSQL-compatible), Window Functions, CTEs |
| Statistical testing | SciPy (A/B test significance) |
| Visualization | Tableau, Matplotlib, Seaborn |

---

## Setup & Usage

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/customer-revenue-analytics-platform.git
cd customer-revenue-analytics-platform
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Run the ETL pipeline
```python
from src.etl import run_etl_pipeline

customers, orders, transactions = run_etl_pipeline(
    customers_path="data/customers.csv",
    orders_path="data/orders.csv",
    transactions_path="data/transactions.csv",
)
print(f"Loaded {len(customers)} customers, {len(orders)} orders")
```

### 4. Run RFM segmentation
```python
from src.rfm import RFMScorer

scorer = RFMScorer()
rfm_results = scorer.fit_transform(orders)
print(rfm_results[["customer_id", "rfm_score", "segment"]].head())
```

### 5. Run the full analysis notebooks
```bash
jupyter notebook notebooks/rfm_segmentation.py
jupyter notebook notebooks/cohort_analysis.py
jupyter notebook notebooks/revenue_analysis.py
```

---

## Key Findings

**RFM Segmentation:** Champions (top RFM scorers) account for 14% of the customer base but generate approximately 48% of total revenue. The At-Risk segment (22% of customers) shows recency scores deteriorating — targeted retention campaigns should prioritize this group.

**Cohort Retention:** The highest-retention acquisition cohort maintained 2.1× better 6-month retention than the lowest. Channel and promotional context at acquisition time are the strongest predictors of long-term value.

**A/B Test — Checkout Flow:** The variant checkout experience produced a statistically significant lift in conversion rate (3.24% → 4.41%, p < 0.01) with a simultaneous Average Order Value increase from R$143.32 to R$152.89. Both metrics improved together — not a trade-off.

**Regional Performance:** Revenue is geographically concentrated, with the top 2 regions contributing disproportionately to total GMV. Expansion investment should target mid-tier regions with strong cohort retention but low acquisition volume.

---

## Next Steps

- Connect the ETL pipeline to a live transaction database (replace CSV ingestion)
- Automate weekly cohort report generation and email delivery
- Build a churn prediction model on top of the RFM features
- Expand A/B testing framework to support multi-variant tests

---

*Built by Akshit Gupta · Purdue University*
