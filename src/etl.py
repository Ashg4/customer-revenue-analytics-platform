"""
etl.py — ETL Pipeline
=====================
Loads raw CSV exports, cleans and validates each dataset,
and returns analysis-ready DataFrames.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple
import logging

logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Loaders
# ---------------------------------------------------------------------------

def load_raw(path: str) -> pd.DataFrame:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {path}")
    df = pd.read_csv(p)
    log.info(f"Loaded {p.name}: {df.shape[0]:,} rows × {df.shape[1]} cols")
    return df


# ---------------------------------------------------------------------------
# Cleaners
# ---------------------------------------------------------------------------

def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    before = len(df)

    # Drop exact duplicates
    df = df.drop_duplicates(subset="customer_id")

    # Parse dates
    df["acquisition_date"] = pd.to_datetime(df["acquisition_date"], errors="coerce")

    # Normalize text fields
    for col in ["acquisition_channel", "region", "country", "segment"]:
        if col in df.columns:
            df[col] = df[col].str.strip().str.title()

    # Drop rows with missing critical fields
    df = df.dropna(subset=["customer_id", "acquisition_date"])

    log.info(f"customers: {before} → {len(df)} rows after cleaning")
    return df


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    before = len(df)

    df = df.drop_duplicates(subset="order_id")
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    # Coerce numeric columns
    for col in ["gross_revenue", "discount_amount", "net_revenue"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    # Validate: net_revenue should equal gross - discount
    computed = (df["gross_revenue"] - df["discount_amount"]).round(2)
    mismatch = (computed != df["net_revenue"].round(2)).sum()
    if mismatch > 0:
        log.warning(f"{mismatch} orders have net_revenue mismatches — recomputing")
        df["net_revenue"] = computed

    # Only keep valid statuses
    valid_statuses = {"Completed", "Refunded", "Cancelled", "Pending"}
    df = df[df["order_status"].isin(valid_statuses)]
    df = df.dropna(subset=["order_id", "customer_id", "order_date"])

    log.info(f"orders: {before} → {len(df)} rows after cleaning")
    return df


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    before = len(df)

    df["transaction_date"] = pd.to_datetime(df["transaction_date"], errors="coerce")
    df["line_revenue"] = pd.to_numeric(df["line_revenue"], errors="coerce").fillna(0.0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1).astype(int)

    # Recompute line_revenue from quantity × unit_price if mismatched
    computed = (df["quantity"] * df["unit_price"]).round(2)
    mismatch = (computed != df["line_revenue"].round(2)).sum()
    if mismatch > 0:
        log.warning(f"{mismatch} transaction line_revenue mismatches — recomputing")
        df["line_revenue"] = computed

    df = df.dropna(subset=["order_id", "transaction_date"])
    df = df[df["line_revenue"] > 0]

    log.info(f"transactions: {before} → {len(df)} rows after cleaning")
    return df


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_referential_integrity(
    customers: pd.DataFrame,
    orders: pd.DataFrame,
) -> None:
    orphan_orders = ~orders["customer_id"].isin(customers["customer_id"])
    if orphan_orders.sum() > 0:
        log.warning(f"{orphan_orders.sum()} orders reference unknown customer_ids")
    else:
        log.info("Referential integrity check passed — all orders have valid customer_ids")


# ---------------------------------------------------------------------------
# Pipeline Entry Point
# ---------------------------------------------------------------------------

def run_etl_pipeline(
    customers_path: str = "data/customers.csv",
    orders_path: str = "data/orders.csv",
    transactions_path: str = "data/transactions.csv",
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Full ETL pipeline: load → clean → validate.

    Returns
    -------
    tuple of (customers, orders, transactions) DataFrames
    """
    log.info("Starting ETL pipeline...")

    customers = clean_customers(load_raw(customers_path))
    orders = clean_orders(load_raw(orders_path))

    # transactions file is optional
    try:
        transactions = clean_transactions(load_raw(transactions_path))
    except FileNotFoundError:
        log.warning("transactions.csv not found — skipping")
        transactions = pd.DataFrame()

    validate_referential_integrity(customers, orders)

    log.info("ETL pipeline complete.")
    return customers, orders, transactions


if __name__ == "__main__":
    customers, orders, transactions = run_etl_pipeline()
    print(f"\nCustomers: {len(customers):,}")
    print(f"Orders:    {len(orders):,}")
    print(f"Transactions: {len(transactions):,}" if len(transactions) else "Transactions: skipped")
