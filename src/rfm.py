"""
rfm.py — RFM Scoring Engine
============================
Scores customers on Recency, Frequency, and Monetary Value
using quintile-based scoring (1–5 per dimension, 3–15 composite).

Segment thresholds are tunable via the RFMScorer constructor.
"""

import pandas as pd
import numpy as np
from datetime import date
from typing import Optional


# Default segment boundaries (inclusive rfm_score ranges)
DEFAULT_SEGMENTS = {
    "Champions":  (13, 15),
    "Loyal":      (9,  12),
    "At Risk":    (6,   8),
    "Churned":    (3,   5),
}


class RFMScorer:
    """
    End-to-end RFM scoring pipeline.

    Parameters
    ----------
    snapshot_date : date, optional
        Reference date for recency calculation. Defaults to today.
    segments : dict, optional
        Mapping of segment name → (min_score, max_score).
    """

    def __init__(
        self,
        snapshot_date: Optional[date] = None,
        segments: Optional[dict] = None,
    ):
        self.snapshot_date = snapshot_date or date.today()
        self.segments = segments or DEFAULT_SEGMENTS

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fit_transform(self, orders: pd.DataFrame) -> pd.DataFrame:
        """
        Compute RFM scores from an orders DataFrame.

        Parameters
        ----------
        orders : pd.DataFrame
            Must contain: customer_id, order_date, net_revenue, order_status.

        Returns
        -------
        pd.DataFrame
            One row per customer with columns:
            recency_days, frequency, monetary_value,
            r_score, f_score, m_score, rfm_score, segment
        """
        orders = orders.copy()
        orders = orders[orders["order_status"] == "Completed"]
        orders["order_date"] = pd.to_datetime(orders["order_date"])

        rfm = self._compute_raw_rfm(orders)
        rfm = self._score_quintiles(rfm)
        rfm["rfm_score"] = rfm["r_score"] + rfm["f_score"] + rfm["m_score"]
        rfm["segment"] = rfm["rfm_score"].apply(self._assign_segment)

        return rfm.reset_index()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compute_raw_rfm(self, orders: pd.DataFrame) -> pd.DataFrame:
        ref = pd.Timestamp(self.snapshot_date)

        rfm = orders.groupby("customer_id").agg(
            recency_days=("order_date", lambda d: (ref - d.max()).days),
            frequency=("order_id", "count"),
            monetary_value=("net_revenue", "sum"),
        )
        return rfm

    def _score_quintiles(self, rfm: pd.DataFrame) -> pd.DataFrame:
        # Recency: lower days → better → higher score (reversed labels)
        rfm["r_score"] = pd.qcut(
            rfm["recency_days"], q=5, labels=[5, 4, 3, 2, 1], duplicates="drop"
        ).astype(int)

        # Frequency and Monetary: higher → better → higher score
        rfm["f_score"] = pd.qcut(
            rfm["frequency"], q=5, labels=[1, 2, 3, 4, 5], duplicates="drop"
        ).astype(int)

        rfm["m_score"] = pd.qcut(
            rfm["monetary_value"], q=5, labels=[1, 2, 3, 4, 5], duplicates="drop"
        ).astype(int)

        return rfm

    def _assign_segment(self, score: int) -> str:
        for segment, (lo, hi) in self.segments.items():
            if lo <= score <= hi:
                return segment
        return "Unknown"

    # ------------------------------------------------------------------
    # Reporting helpers
    # ------------------------------------------------------------------

    def segment_summary(self, rfm: pd.DataFrame) -> pd.DataFrame:
        """Aggregate RFM metrics by segment."""
        return (
            rfm.groupby("segment")
            .agg(
                customer_count=("customer_id", "count"),
                avg_recency=("recency_days", "mean"),
                avg_frequency=("frequency", "mean"),
                avg_monetary=("monetary_value", "mean"),
                total_revenue=("monetary_value", "sum"),
            )
            .round(2)
            .assign(
                revenue_share_pct=lambda d: (
                    d["total_revenue"] / d["total_revenue"].sum() * 100
                ).round(1)
            )
            .sort_values("avg_monetary", ascending=False)
        )


if __name__ == "__main__":
    import sys
    sys.path.append("..")
    from src.etl import run_etl_pipeline

    _, orders, _ = run_etl_pipeline()

    scorer = RFMScorer()
    rfm = scorer.fit_transform(orders)
    print(f"\nRFM scored: {len(rfm)} customers")
    print(rfm[["customer_id", "recency_days", "frequency", "monetary_value", "rfm_score", "segment"]].head(10).to_string(index=False))

    print("\nSegment Summary:")
    print(scorer.segment_summary(rfm).to_string())
