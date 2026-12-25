"""Centralized, cached, read-only data layer for the Zippto Night Owl dashboard.

Key guarantees:
1. Primary source: Read-only SQLite URI connection to data/processed/zippto_night_owl.db.
2. Graceful fallback: Pre-aggregated, anonymized CSV/JSON exports in reports/ when DB is absent
   (enables clean Streamlit Community Cloud deployment without committing raw data or PII).
3. Zero PII exposure: Never selects or returns customer_id, rider_id, names, emails, or phones.
4. Parameterized SQL filters for city, date range, period, hour, week, and experiment group.
5. Exact ITT denominators preserved for experiment queries (including zero-order customers).
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional, Sequence, Tuple

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.cleaning.config import (  # noqa: E402
    CANONICAL_CITIES,
    DB_PATH,
    PROCESSED_DIR,
    REPORTS_DIR,
    SQL_DIR,
)

ANALYSIS_DIR = REPORTS_DIR / "analysis"
EXPERIMENT_DIR = REPORTS_DIR / "experiment"
CLEANING_SUMMARY_PATH = PROCESSED_DIR / "cleaning_audit_summary.json"
DEFAULT_MIN_DATE = "2026-08-03"
DEFAULT_MAX_DATE = "2026-11-22"
LAUNCH_DATE = "2026-09-28"

# Forbidden PII columns enforced by automated tests.
FORBIDDEN_PII_COLUMNS = {"customer_id", "email", "phone", "address", "name", "rider_id"}


def has_live_sqlite(db_path: Path = DB_PATH) -> bool:
    return db_path.exists() and db_path.stat().st_size > 0


def _open_readonly(db_path: Path = DB_PATH) -> sqlite3.Connection:
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.execute("PRAGMA query_only = ON;")
    return conn


def _week_expr(alias: str = "d") -> str:
    return f"CAST((julianday({alias}.ist_date) - julianday('{DEFAULT_MIN_DATE}')) / 7 AS INTEGER) + 1"


def _build_order_where(
    cities: Optional[Sequence[str]] = None,
    date_start: Optional[str] = None,
    date_end: Optional[str] = None,
    periods: Optional[Sequence[str]] = None,
    hours: Optional[Sequence[int]] = None,
    weeks: Optional[Sequence[int]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    post_launch_only: bool = False,
    alias: str = "d",
) -> Tuple[str, List[Any]]:
    clauses: List[str] = ["1=1"]
    params: List[Any] = []

    if post_launch_only:
        clauses.append(f"{alias}.is_post_launch = 1")
    if cities:
        ph = ",".join("?" for _ in cities)
        clauses.append(f"{alias}.city IN ({ph})")
        params.extend(list(cities))
    if date_start:
        clauses.append(f"{alias}.ist_date >= ?")
        params.append(str(date_start))
    if date_end:
        clauses.append(f"{alias}.ist_date <= ?")
        params.append(str(date_end))
    if periods:
        ph = ",".join("?" for _ in periods)
        clauses.append(f"{alias}.period IN ({ph})")
        params.extend(list(periods))
    if hours is not None and len(hours) > 0:
        ph = ",".join("?" for _ in hours)
        clauses.append(f"{alias}.ist_hour IN ({ph})")
        params.extend([int(h) for h in hours])
    if weeks:
        ph = ",".join("?" for _ in weeks)
        clauses.append(f"{_week_expr(alias)} IN ({ph})")
        params.extend([int(w) for w in weeks])
    if experiment_groups:
        ph = ",".join("?" for _ in experiment_groups)
        clauses.append(f"e.experiment_group IN ({ph})")
        params.extend(list(experiment_groups))

    return " AND ".join(clauses), params


def query_filtered_period_kpis(
    cities: Optional[Sequence[str]] = None,
    date_start: Optional[str] = LAUNCH_DATE,
    date_end: Optional[str] = DEFAULT_MAX_DATE,
    periods: Optional[Sequence[str]] = None,
    hours: Optional[Sequence[int]] = None,
    weeks: Optional[Sequence[int]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    post_launch_only: bool = False,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Return aggregated KPIs grouped by period (night / day) using parameterized SQL."""
    where_sql, params = _build_order_where(
        cities=cities, date_start=date_start, date_end=date_end,
        periods=periods, hours=hours, weeks=weeks,
        experiment_groups=experiment_groups, post_launch_only=post_launch_only,
    )
    sql = f"""
        SELECT
            d.period,
            COUNT(*) AS orders,
            COUNT(DISTINCT d.customer_id) AS unique_customers,
            SUM(d.gmv) AS gross_gmv,
            SUM(d.refund_gmv) AS refund_gmv_negative,
            SUM(d.net_gmv) AS net_gmv,
            SUM(d.discount) AS total_discount,
            SUM(d.delivery_fee) AS delivery_fee,
            SUM(d.gross_margin_pre_refund) AS goods_margin_pre_refund,
            SUM(d.net_revenue_pre_refund) AS net_revenue_pre_refund,
            SUM(d.gross_margin_refund_adj) AS goods_margin_refund_adj,
            SUM(d.net_revenue_refund_adj) AS net_revenue_refund_adj,
            SUM(d.rider_cost) AS rider_cost,
            SUM(d.packaging_cost) AS packaging_cost,
            SUM(d.store_night_cost_allocated) AS allocated_store_cost,
            SUM(d.cm_pre_refund_excl_store) AS cm_pre_refund_excl_store,
            SUM(d.cm_pre_refund) AS cm_pre_refund,
            SUM(d.cm_refund_adj_excl_store) AS cm_refund_adj_excl_store,
            SUM(d.cm_refund_adj) AS cm_refund_adj,
            SUM(d.is_on_time) AS on_time_orders,
            SUM(d.has_refund) AS refunded_orders
        FROM delivered_orders d
        JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
        WHERE {where_sql}
        GROUP BY d.period
        ORDER BY CASE d.period WHEN 'night' THEN 1 ELSE 2 END
    """
    conn = _open_readonly(db_path)
    try:
        df = pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
    return df


def query_filtered_hourly(
    cities: Optional[Sequence[str]] = None,
    date_start: Optional[str] = LAUNCH_DATE,
    date_end: Optional[str] = DEFAULT_MAX_DATE,
    periods: Optional[Sequence[str]] = None,
    hours: Optional[Sequence[int]] = None,
    weeks: Optional[Sequence[int]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Hourly (0-23 IST) order volume and profitability with closed hours explicit."""
    where_sql, params = _build_order_where(
        cities=cities, date_start=date_start, date_end=date_end,
        periods=periods, hours=hours, weeks=weeks,
        experiment_groups=experiment_groups,
    )
    sql = f"""
        SELECT
            rc.hour AS ist_hour,
            CASE WHEN rc.hour IN (0, 1, 2, 3) THEN 'night' ELSE 'day' END AS period,
            rc.rider_cost_per_order,
            COUNT(d.order_id) AS orders,
            COALESCE(SUM(d.gmv), 0.0) AS gross_gmv,
            COALESCE(SUM(d.net_gmv), 0.0) AS net_gmv,
            COALESCE(SUM(d.cm_pre_refund), 0.0) AS cm_pre_refund,
            COALESCE(SUM(d.cm_refund_adj), 0.0) AS cm_refund_adj,
            COALESCE(SUM(d.cm_refund_adj_excl_store), 0.0) AS cm_refund_adj_excl_store,
            COALESCE(SUM(d.is_on_time), 0) AS on_time_orders,
            COALESCE(SUM(d.has_refund), 0) AS refunded_orders
        FROM dim_cost_rider_by_hour rc
        LEFT JOIN (
            SELECT d.*
            FROM delivered_orders d
            JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
            WHERE {where_sql}
        ) d ON rc.hour = d.ist_hour
        GROUP BY rc.hour, rc.rider_cost_per_order
        ORDER BY rc.hour
    """
    conn = _open_readonly(db_path)
    try:
        df = pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
    df["cm_refund_adj_per_order"] = df.apply(
        lambda r: (r["cm_refund_adj"] / r["orders"]) if r["orders"] > 0 else None, axis=1
    )
    df["on_time_pct"] = df.apply(
        lambda r: (100.0 * r["on_time_orders"] / r["orders"]) if r["orders"] > 0 else None, axis=1
    )
    return df


def query_filtered_city_night_economics(
    cities: Optional[Sequence[str]] = None,
    date_start: Optional[str] = LAUNCH_DATE,
    date_end: Optional[str] = DEFAULT_MAX_DATE,
    hours: Optional[Sequence[int]] = None,
    weeks: Optional[Sequence[int]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """City-level post-launch night economics using exact store_nights fixed costs.

    Fixed store-night costs are filtered by city and date/week (never shrunk when filtering
    to a single experiment arm — instead clearly annotated as store-level overhead).
    """
    sn_clauses = ["1=1"]
    sn_params: List[Any] = []
    if cities:
        ph = ",".join("?" for _ in cities)
        sn_clauses.append(f"city IN ({ph})")
        sn_params.extend(list(cities))
    if date_start:
        sn_clauses.append("night_date >= ?")
        sn_params.append(str(date_start))
    if date_end:
        sn_clauses.append("night_date <= ?")
        sn_params.append(str(date_end))
    if weeks:
        ph = ",".join("?" for _ in weeks)
        sn_clauses.append(
            f"CAST((julianday(night_date) - julianday('{DEFAULT_MIN_DATE}')) / 7 AS INTEGER) + 1 IN ({ph})"
        )
        sn_params.extend([int(w) for w in weeks])

    ord_where, ord_params = _build_order_where(
        cities=cities, date_start=date_start, date_end=date_end,
        periods=["night"], hours=hours, weeks=weeks,
        experiment_groups=experiment_groups, post_launch_only=True,
    )
    sql = f"""
        WITH sn AS (
            SELECT city, COUNT(*) AS store_nights, SUM(fixed_store_cost) AS fixed_store_cost
            FROM store_nights
            WHERE {" AND ".join(sn_clauses)}
            GROUP BY city
        ),
        ord AS (
            SELECT
                d.city,
                COUNT(*) AS night_orders,
                SUM(d.gmv) AS gross_gmv,
                SUM(d.refund_gmv) AS refund_gmv_negative,
                SUM(d.net_gmv) AS net_gmv,
                SUM(d.discount) AS total_discount,
                SUM(d.delivery_fee) AS delivery_fee,
                SUM(d.rider_cost) AS rider_cost,
                SUM(d.packaging_cost) AS packaging_cost,
                SUM(d.store_night_cost_allocated) AS allocated_store_cost,
                SUM(d.cm_pre_refund_excl_store) AS cm_pre_refund_excl_store,
                SUM(d.cm_refund_adj_excl_store) AS cm_refund_adj_excl_store,
                SUM(d.cm_pre_refund) AS cm_pre_refund,
                SUM(d.cm_refund_adj) AS cm_refund_adj,
                SUM(d.is_on_time) AS on_time_orders,
                SUM(d.has_refund) AS refunded_orders
            FROM delivered_orders d
            JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
            WHERE {ord_where}
            GROUP BY d.city
        )
        SELECT
            sn.city,
            sn.store_nights,
            sn.fixed_store_cost,
            COALESCE(ord.night_orders, 0) AS night_orders,
            COALESCE(ord.gross_gmv, 0.0) AS gross_gmv,
            COALESCE(ord.refund_gmv_negative, 0.0) AS refund_gmv_negative,
            COALESCE(ord.net_gmv, 0.0) AS net_gmv,
            COALESCE(ord.total_discount, 0.0) AS total_discount,
            COALESCE(ord.delivery_fee, 0.0) AS delivery_fee,
            COALESCE(ord.rider_cost, 0.0) AS rider_cost,
            COALESCE(ord.packaging_cost, 0.0) AS packaging_cost,
            COALESCE(ord.allocated_store_cost, 0.0) AS allocated_store_cost,
            COALESCE(ord.cm_pre_refund_excl_store, 0.0) AS cm_pre_refund_excl_store,
            COALESCE(ord.cm_refund_adj_excl_store, 0.0) AS cm_refund_adj_excl_store,
            COALESCE(ord.cm_pre_refund, 0.0) AS cm_pre_refund,
            COALESCE(ord.cm_refund_adj, 0.0) AS cm_refund_adj,
            COALESCE(ord.on_time_orders, 0) AS on_time_orders,
            COALESCE(ord.refunded_orders, 0) AS refunded_orders
        FROM sn
        LEFT JOIN ord ON sn.city = ord.city
        ORDER BY CASE WHEN COALESCE(ord.night_orders, 0) > 0 THEN ord.cm_refund_adj / ord.night_orders ELSE 0 END ASC
    """
    conn = _open_readonly(db_path)
    try:
        df = pd.read_sql_query(sql, conn, params=sn_params + ord_params)
    finally:
        conn.close()

    df["orders_per_store_night"] = df.apply(
        lambda r: r["night_orders"] / r["store_nights"] if r["store_nights"] > 0 else 0.0, axis=1
    )
    df["cm_refund_adj_per_order"] = df.apply(
        lambda r: r["cm_refund_adj"] / r["night_orders"] if r["night_orders"] > 0 else None, axis=1
    )
    df["cm_pre_refund_per_order"] = df.apply(
        lambda r: r["cm_pre_refund"] / r["night_orders"] if r["night_orders"] > 0 else None, axis=1
    )
    df["var_cm_refund_adj_per_order"] = df.apply(
        lambda r: r["cm_refund_adj_excl_store"] / r["night_orders"] if r["night_orders"] > 0 else None, axis=1
    )
    df["store_cost_per_order"] = df.apply(
        lambda r: r["allocated_store_cost"] / r["night_orders"] if r["night_orders"] > 0 else None, axis=1
    )
    df["on_time_pct"] = df.apply(
        lambda r: 100.0 * r["on_time_orders"] / r["night_orders"] if r["night_orders"] > 0 else None, axis=1
    )
    df["refund_rate_pct"] = df.apply(
        lambda r: 100.0 * (-r["refund_gmv_negative"]) / r["gross_gmv"] if r["gross_gmv"] > 0 else None, axis=1
    )
    return df


def query_filtered_experiment_itt(
    cities: Optional[Sequence[str]] = None,
    weeks: Optional[Sequence[int]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Exact Intention-to-Treat summary retaining ALL assigned users (incl. 0-order users).

    Strictly reports variable CM (excl. fixed night-store cost) as primary causal profitability
    so fixed overhead is never unfairly assigned to the higher-volume treatment arm.
    """
    u_clauses = ["1=1"]
    u_params: List[Any] = []
    if cities:
        ph = ",".join("?" for _ in cities)
        u_clauses.append(f"c.city IN ({ph})")
        u_params.extend(list(cities))
    if experiment_groups:
        ph = ",".join("?" for _ in experiment_groups)
        u_clauses.append(f"e.experiment_group IN ({ph})")
        u_params.extend(list(experiment_groups))

    o_clauses = ["d.is_post_launch = 1", "d.is_night = 1"]
    o_params: List[Any] = []
    if cities:
        ph = ",".join("?" for _ in cities)
        o_clauses.append(f"d.city IN ({ph})")
        o_params.extend(list(cities))
    if weeks:
        ph = ",".join("?" for _ in weeks)
        o_clauses.append(f"{_week_expr('d')} IN ({ph})")
        o_params.extend([int(w) for w in weeks])

    sql = f"""
        WITH user_orders AS (
            SELECT
                d.customer_id,
                COUNT(d.order_id) AS night_orders,
                SUM(d.gmv) AS night_gmv,
                SUM(d.net_gmv) AS night_net_gmv,
                SUM(d.delivery_fee) AS night_delivery_fee,
                SUM(d.cm_pre_refund_excl_store) AS var_cm_pre,
                SUM(d.cm_refund_adj_excl_store) AS var_cm_adj,
                SUM(d.is_on_time) AS on_time_orders,
                SUM(d.has_refund) AS refunded_orders
            FROM delivered_orders d
            WHERE {" AND ".join(o_clauses)}
            GROUP BY d.customer_id
        ),
        itt AS (
            SELECT
                e.experiment_group,
                c.city,
                COALESCE(u.night_orders, 0) AS night_orders,
                CASE WHEN COALESCE(u.night_orders, 0) > 0 THEN 1 ELSE 0 END AS converted,
                COALESCE(u.night_gmv, 0.0) AS night_gmv,
                COALESCE(u.night_net_gmv, 0.0) AS night_net_gmv,
                COALESCE(u.night_delivery_fee, 0.0) AS night_delivery_fee,
                COALESCE(u.var_cm_pre, 0.0) AS var_cm_pre,
                COALESCE(u.var_cm_adj, 0.0) AS var_cm_adj,
                COALESCE(u.on_time_orders, 0) AS on_time_orders,
                COALESCE(u.refunded_orders, 0) AS refunded_orders
            FROM dim_experiment_assignment e
            JOIN dim_customers c ON e.customer_id = c.customer_id
            LEFT JOIN user_orders u ON e.customer_id = u.customer_id
            WHERE {" AND ".join(u_clauses)}
        )
        SELECT
            experiment_group,
            COUNT(*) AS assigned_users,
            SUM(converted) AS unique_ordering_customers,
            SUM(CASE WHEN night_orders = 0 THEN 1 ELSE 0 END) AS zero_order_users,
            SUM(night_orders) AS total_night_orders,
            100.0 * SUM(converted) / COUNT(*) AS conversion_rate_pct,
            1.0 * SUM(night_orders) / COUNT(*) AS orders_per_assigned_user,
            CASE WHEN SUM(converted) > 0 THEN 1.0 * SUM(night_orders) / SUM(converted) ELSE NULL END AS orders_per_active_customer,
            CASE WHEN SUM(night_orders) > 0 THEN SUM(night_gmv) / SUM(night_orders) ELSE NULL END AS aov_gross_gmv_conditional,
            CASE WHEN SUM(night_orders) > 0 THEN SUM(night_net_gmv) / SUM(night_orders) ELSE NULL END AS aov_net_gmv_conditional,
            CASE WHEN SUM(night_orders) > 0 THEN SUM(night_delivery_fee) / SUM(night_orders) ELSE NULL END AS avg_delivery_fee_per_order,
            CASE WHEN SUM(night_orders) > 0 THEN 100.0 * SUM(on_time_orders) / SUM(night_orders) ELSE NULL END AS on_time_pct,
            CASE WHEN SUM(night_orders) > 0 THEN 100.0 * SUM(refunded_orders) / SUM(night_orders) ELSE NULL END AS refunded_order_rate_pct,
            SUM(night_gmv) / COUNT(*) AS gmv_per_assigned_user,
            SUM(var_cm_pre) / COUNT(*) AS var_cm_pre_per_assigned_user,
            SUM(var_cm_adj) / COUNT(*) AS var_cm_adj_per_assigned_user,
            SUM(var_cm_adj) AS total_var_cm_adj
        FROM itt
        GROUP BY experiment_group
        ORDER BY CASE experiment_group WHEN 'free_delivery' THEN 1 ELSE 2 END
    """
    conn = _open_readonly(db_path)
    try:
        df = pd.read_sql_query(sql, conn, params=o_params + u_params)
    finally:
        conn.close()
    return df


def query_filtered_store_nights(
    cities: Optional[Sequence[str]] = None,
    date_start: Optional[str] = LAUNCH_DATE,
    date_end: Optional[str] = DEFAULT_MAX_DATE,
    weeks: Optional[Sequence[int]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Aggregated store-level night density and profitability (no customer PII)."""
    clauses = ["1=1"]
    params: List[Any] = []
    if cities:
        ph = ",".join("?" for _ in cities)
        clauses.append(f"sn.city IN ({ph})")
        params.extend(list(cities))
    if date_start:
        clauses.append("sn.night_date >= ?")
        params.append(str(date_start))
    if date_end:
        clauses.append("sn.night_date <= ?")
        params.append(str(date_end))
    if weeks:
        ph = ",".join("?" for _ in weeks)
        clauses.append(
            f"CAST((julianday(sn.night_date) - julianday('{DEFAULT_MIN_DATE}')) / 7 AS INTEGER) + 1 IN ({ph})"
        )
        params.extend([int(w) for w in weeks])

    sql = f"""
        WITH night_agg AS (
            SELECT
                store_id,
                ist_date,
                COUNT(order_id) AS order_cnt,
                SUM(cm_refund_adj_excl_store) AS var_cm_adj,
                SUM(cm_refund_adj) AS loaded_cm_adj,
                SUM(is_on_time) AS on_time_cnt
            FROM delivered_orders
            WHERE is_post_launch = 1
              AND is_night = 1
            GROUP BY store_id, ist_date
        )
        SELECT
            sn.store_id,
            sn.city,
            COUNT(*) AS store_nights,
            SUM(sn.delivered_night_orders) AS night_orders,
            ROUND(AVG(sn.delivered_night_orders), 2) AS avg_orders_per_night,
            ROUND(SUM(sn.fixed_store_cost), 2) AS fixed_store_cost,
            ROUND(COALESCE(SUM(na.var_cm_adj), 0.0), 2) AS total_var_cm_refund_adj,
            ROUND(COALESCE(SUM(na.loaded_cm_adj), 0.0), 2) AS total_cm_refund_adj,
            CASE WHEN SUM(sn.delivered_night_orders) > 0
                 THEN ROUND(COALESCE(SUM(na.loaded_cm_adj), 0.0) / SUM(sn.delivered_night_orders), 2)
                 ELSE NULL END AS cm_refund_adj_per_order,
            CASE WHEN SUM(sn.delivered_night_orders) > 0
                 THEN ROUND(100.0 * COALESCE(SUM(na.on_time_cnt), 0) / SUM(sn.delivered_night_orders), 2)
                 ELSE NULL END AS on_time_pct
        FROM store_nights sn
        LEFT JOIN night_agg na
            ON sn.store_id = na.store_id
           AND sn.night_date = na.ist_date
        WHERE {" AND ".join(clauses)}
        GROUP BY sn.store_id, sn.city
        ORDER BY avg_orders_per_night ASC
    """
    conn = _open_readonly(db_path)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def query_filtered_weekly(
    cities: Optional[Sequence[str]] = None,
    periods: Optional[Sequence[str]] = None,
    experiment_groups: Optional[Sequence[str]] = None,
    db_path: Path = DB_PATH,
) -> pd.DataFrame:
    """Weekly (Weeks 1-16) aggregated trend (no PII)."""
    where_sql, params = _build_order_where(
        cities=cities, periods=periods, experiment_groups=experiment_groups
    )
    sql = f"""
        SELECT
            {_week_expr('d')} AS week_num,
            MIN(d.ist_date) AS week_start_date,
            MAX(d.ist_date) AS week_end_date,
            d.period,
            COUNT(*) AS orders,
            SUM(d.gmv) AS gross_gmv,
            SUM(d.net_gmv) AS net_gmv,
            SUM(d.cm_refund_adj) AS cm_refund_adj,
            SUM(d.cm_refund_adj_excl_store) AS cm_refund_adj_excl_store,
            SUM(d.is_on_time) AS on_time_orders,
            SUM(d.has_refund) AS refunded_orders
        FROM delivered_orders d
        JOIN dim_experiment_assignment e ON d.customer_id = e.customer_id
        WHERE {where_sql}
        GROUP BY week_num, d.period
        ORDER BY week_num, CASE d.period WHEN 'night' THEN 1 ELSE 2 END
    """
    conn = _open_readonly(db_path)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def load_demo_period_kpis() -> pd.DataFrame:
    """Load pre-aggregated post-launch period KPIs matching query_filtered_period_kpis() schema."""
    ue = load_static_csv("analysis", "unit_economics_summary.csv")
    q05 = load_static_csv("analysis", "q05_on_time_pct.csv")
    q09 = load_static_csv("analysis", "q09_refund_rate.csv")
    ue_p = ue.loc[ue["period"].isin(["night", "day"])].copy()
    df = (
        ue_p.merge(q05[["period", "on_time_orders"]], on="period", how="left")
        .merge(q09[["period", "refunded_orders"]], on="period", how="left")
        .rename(
            columns={
                "delivery_fee_revenue": "delivery_fee",
                "fixed_night_store_cost": "allocated_store_cost",
            }
        )
    )
    required = [
        "period", "orders", "gross_gmv", "refund_gmv_negative", "net_gmv",
        "total_discount", "delivery_fee", "goods_margin_pre_refund",
        "net_revenue_pre_refund", "goods_margin_refund_adj",
        "net_revenue_refund_adj", "rider_cost", "packaging_cost",
        "allocated_store_cost", "cm_pre_refund_excl_store", "cm_pre_refund",
        "cm_refund_adj_excl_store", "cm_refund_adj", "on_time_orders",
        "refunded_orders",
    ]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Demo Mode period KPIs missing required columns: {missing}")
    return df[required].sort_values("period", key=lambda s: s.map({"night": 0, "day": 1})).reset_index(drop=True)


def load_demo_city_night_economics() -> pd.DataFrame:
    """Load pre-aggregated city night economics matching query_filtered_city_night_economics() schema."""
    bcp = load_static_csv("analysis", "breakdown_city_period.csv")
    q07 = load_static_csv("analysis", "q07_worst_city_night_cm.csv")
    night_bcp = bcp.loc[bcp["period"] == "night"].copy()
    df = night_bcp.merge(q07[["city", "store_nights"]], on="city", how="left").rename(
        columns={
            "orders": "night_orders",
            "fixed_store_cost_total": "fixed_store_cost",
            "total_cm_pre_refund": "cm_pre_refund",
            "total_cm_refund_adj": "cm_refund_adj",
            "cm_refund_adj_excl_store_per_order": "var_cm_refund_adj_per_order",
        }
    )
    df["allocated_store_cost"] = df["fixed_store_cost"]
    df["refund_gmv_negative"] = -df["refunded_gmv_abs"]
    df["rider_cost"] = df["rider_cost_per_order"] * df["night_orders"]
    df["packaging_cost"] = df["packaging_cost_per_order"] * df["night_orders"]
    df["orders_per_store_night"] = df["night_orders"] / df["store_nights"]
    df["refund_rate_pct"] = df["refund_rate_gmv_pct"]
    required = [
        "city", "store_nights", "fixed_store_cost", "night_orders",
        "gross_gmv", "refund_gmv_negative", "net_gmv", "rider_cost",
        "packaging_cost", "allocated_store_cost", "cm_pre_refund",
        "cm_refund_adj", "orders_per_store_night", "cm_refund_adj_per_order",
        "cm_pre_refund_per_order", "var_cm_refund_adj_per_order",
        "store_cost_per_order", "on_time_pct", "refund_rate_pct",
    ]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Demo Mode city night economics missing required columns: {missing}")
    return df[required].sort_values("cm_refund_adj_per_order", ascending=True).reset_index(drop=True)


def load_demo_hourly() -> pd.DataFrame:
    """Load pre-aggregated hourly breakdown matching query_filtered_hourly() schema."""
    df = load_static_csv("analysis", "breakdown_hourly.csv").copy()
    required = ["ist_hour", "period", "rider_cost_per_order", "orders", "cm_refund_adj_per_order", "on_time_pct"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Demo Mode hourly breakdown missing required columns: {missing}")
    return df.sort_values("ist_hour").reset_index(drop=True)


def load_demo_experiment_itt() -> pd.DataFrame:
    """Load pre-aggregated ITT summary matching query_filtered_experiment_itt() schema."""
    q12 = load_static_csv("analysis", "q12_experiment_lift.csv")
    summary = load_experiment_summary()
    mv = summary["metric_verification"]
    var_cm_map = {
        "free_delivery": float(mv["free_delivery"]["var_cm_refund_adj_per_assigned_user"]),
        "control": float(mv["control"]["var_cm_refund_adj_per_assigned_user"]),
    }
    aov_gross_map = {
        "free_delivery": float(mv["free_delivery"]["aov_gross_gmv"]),
        "control": float(mv["control"]["aov_gross_gmv"]),
    }
    aov_net_map = {
        "free_delivery": float(mv["free_delivery"]["aov_net_gmv"]),
        "control": float(mv["control"]["aov_net_gmv"]),
    }
    df = q12.rename(
        columns={
            "active_night_users": "unique_ordering_customers",
            "night_conversion_pct": "conversion_rate_pct",
            "night_orders_per_assigned_user": "orders_per_assigned_user",
        }
    ).copy()
    df["zero_order_users"] = df["assigned_users"] - df["unique_ordering_customers"]
    df["orders_per_active_customer"] = df["total_night_orders"] / df["unique_ordering_customers"]
    df["var_cm_adj_per_assigned_user"] = df["experiment_group"].map(var_cm_map)
    df["aov_gross_gmv_conditional"] = df["experiment_group"].map(aov_gross_map)
    df["aov_net_gmv_conditional"] = df["experiment_group"].map(aov_net_map)
    required = [
        "experiment_group", "assigned_users", "unique_ordering_customers",
        "zero_order_users", "total_night_orders", "conversion_rate_pct",
        "orders_per_assigned_user", "orders_per_active_customer",
        "aov_gross_gmv_conditional", "aov_net_gmv_conditional",
        "avg_delivery_fee_per_order", "gmv_per_assigned_user",
        "var_cm_adj_per_assigned_user",
    ]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Demo Mode experiment ITT missing required columns: {missing}")
    return df[required].sort_values(
        "experiment_group", key=lambda s: s.map({"free_delivery": 0, "control": 1})
    ).reset_index(drop=True)


def load_static_csv(subdir: str, filename: str) -> pd.DataFrame:
    """Load pre-aggregated, anonymized CSV export from reports/analysis or reports/experiment."""
    base = ANALYSIS_DIR if subdir == "analysis" else EXPERIMENT_DIR
    return pd.read_csv(base / filename)


def load_experiment_summary() -> Dict[str, Any]:
    return json.loads((EXPERIMENT_DIR / "experiment_summary.json").read_text(encoding="utf-8"))


def load_cleaning_audit() -> Dict[str, Any]:
    if CLEANING_SUMMARY_PATH.exists():
        return json.loads(CLEANING_SUMMARY_PATH.read_text(encoding="utf-8"))
    # Fallback minimal summary derived from committed q10/q11/q01 CSVs
    q01 = load_static_csv("analysis", "q01_delivered_orders.csv").iloc[0]
    q10 = load_static_csv("analysis", "q10_duplicates_removed.csv").iloc[0]
    q11 = load_static_csv("analysis", "q11_utc_raw_rows.csv").iloc[0]
    return {
        "raw_orders_rows": int(q11["total_raw_rows_reconciled"]),
        "delivered_unique_orders_all_16w": int(q01["delivered_orders_all_16w"]),
        "utc_raw_rows": int(q11["raw_rows_stamped_in_utc"]),
        "duplicate_summary": {
            "duplicate_rows_removed": int(q10["duplicate_rows_removed"]),
            "by_dup_type_groups": {
                "exact_duplicate": int(q10["exact_duplicates_removed"]),
                "format_or_spelling_only": int(q10["format_or_spelling_duplicates_removed"]),
            },
        },
    }


def load_sql_text(filename: str) -> str:
    return (SQL_DIR / filename).read_text(encoding="utf-8")


# --- Streamlit cached wrappers ---
@st.cache_data(ttl=600, show_spinner=False)
def cached_period_kpis(
    cities: Tuple[str, ...],
    date_start: str,
    date_end: str,
    periods: Tuple[str, ...],
    hours: Tuple[int, ...],
    weeks: Tuple[int, ...],
    experiment_groups: Tuple[str, ...],
) -> pd.DataFrame:
    return query_filtered_period_kpis(
        cities=cities, date_start=date_start, date_end=date_end,
        periods=periods, hours=hours, weeks=weeks, experiment_groups=experiment_groups,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_hourly(
    cities: Tuple[str, ...],
    date_start: str,
    date_end: str,
    periods: Tuple[str, ...],
    hours: Tuple[int, ...],
    weeks: Tuple[int, ...],
    experiment_groups: Tuple[str, ...],
) -> pd.DataFrame:
    return query_filtered_hourly(
        cities=cities, date_start=date_start, date_end=date_end,
        periods=periods, hours=hours, weeks=weeks, experiment_groups=experiment_groups,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_city_night_economics(
    cities: Tuple[str, ...],
    date_start: str,
    date_end: str,
    hours: Tuple[int, ...],
    weeks: Tuple[int, ...],
    experiment_groups: Tuple[str, ...],
) -> pd.DataFrame:
    return query_filtered_city_night_economics(
        cities=cities, date_start=date_start, date_end=date_end,
        hours=hours, weeks=weeks, experiment_groups=experiment_groups,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_experiment_itt(
    cities: Tuple[str, ...],
    weeks: Tuple[int, ...],
    experiment_groups: Tuple[str, ...],
) -> pd.DataFrame:
    return query_filtered_experiment_itt(
        cities=cities, weeks=weeks, experiment_groups=experiment_groups,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_store_nights(
    cities: Tuple[str, ...],
    date_start: str,
    date_end: str,
    weeks: Tuple[int, ...],
) -> pd.DataFrame:
    return query_filtered_store_nights(
        cities=cities, date_start=date_start, date_end=date_end, weeks=weeks,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_weekly(
    cities: Tuple[str, ...],
    periods: Tuple[str, ...],
    experiment_groups: Tuple[str, ...],
) -> pd.DataFrame:
    return query_filtered_weekly(cities=cities, periods=periods, experiment_groups=experiment_groups)


@st.cache_data(ttl=600, show_spinner=False)
def cached_demo_period_kpis() -> pd.DataFrame:
    return load_demo_period_kpis()


@st.cache_data(ttl=600, show_spinner=False)
def cached_demo_city_night_economics() -> pd.DataFrame:
    return load_demo_city_night_economics()


@st.cache_data(ttl=600, show_spinner=False)
def cached_demo_hourly() -> pd.DataFrame:
    return load_demo_hourly()


@st.cache_data(ttl=600, show_spinner=False)
def cached_demo_experiment_itt() -> pd.DataFrame:
    return load_demo_experiment_itt()


@st.cache_data(ttl=600, show_spinner=False)
def cached_static_csv(subdir: str, filename: str) -> pd.DataFrame:
    return load_static_csv(subdir, filename)


@st.cache_data(ttl=600, show_spinner=False)
def cached_experiment_summary() -> Dict[str, Any]:
    return load_experiment_summary()


@st.cache_data(ttl=600, show_spinner=False)
def cached_cleaning_audit() -> Dict[str, Any]:
    return load_cleaning_audit()


def render_data_source_badge() -> bool:
    """Render sidebar data-source badge and return True if live SQLite is available."""
    live = has_live_sqlite()
    if live:
        st.sidebar.markdown(
            '<span class="source-badge">● Live SQLite (Read-Only)</span>',
            unsafe_allow_html=True,
        )
    else:
        st.sidebar.markdown(
            '<span class="source-badge source-badge-demo">● Aggregated Reports (Demo Mode)</span>',
            unsafe_allow_html=True,
        )
    return live


def render_sidebar_filters(
    show_period: bool = True,
    show_hour: bool = True,
    show_experiment: bool = True,
    show_date_range: bool = True,
    show_week: bool = True,
    default_post_launch: bool = True,
) -> Dict[str, Any]:
    """Render consistent, visually separated sidebar filters across dashboard pages."""
    st.sidebar.markdown('<div class="sidebar-section-label">Slice & Filter Data</div>', unsafe_allow_html=True)
    cities = st.sidebar.multiselect(
        "📍 City",
        options=list(CANONICAL_CITIES),
        default=list(CANONICAL_CITIES),
    )

    date_start = LAUNCH_DATE if default_post_launch else DEFAULT_MIN_DATE
    date_end = DEFAULT_MAX_DATE
    if show_date_range:
        min_dt = pd.to_datetime(DEFAULT_MIN_DATE).date()
        max_dt = pd.to_datetime(DEFAULT_MAX_DATE).date()
        def_start = pd.to_datetime(LAUNCH_DATE if default_post_launch else DEFAULT_MIN_DATE).date()
        picked = st.sidebar.date_input(
            "📅 Date Range (IST)",
            value=(def_start, max_dt),
            min_value=min_dt,
            max_value=max_dt,
        )
        if isinstance(picked, (tuple, list)) and len(picked) == 2:
            date_start, date_end = picked[0].isoformat(), picked[1].isoformat()
        elif isinstance(picked, (tuple, list)) and len(picked) == 1:
            date_start = date_end = picked[0].isoformat()

    periods = ["night", "day"]
    if show_period:
        periods = st.sidebar.multiselect(
            "🌙 Operating Period",
            options=["night", "day"],
            default=["night", "day"],
            help="Night = 00:00–03:59 IST · Day = 06:00–23:59 IST",
        )

    hours: List[int] = list(range(24))
    if show_hour:
        hr_range = st.sidebar.slider("⏱️ Hour Window (IST)", min_value=0, max_value=23, value=(0, 23))
        hours = list(range(hr_range[0], hr_range[1] + 1))

    weeks: List[int] = list(range(9 if default_post_launch else 1, 17))
    if show_week:
        w_min = 9 if default_post_launch else 1
        wk_range = st.sidebar.slider(
            "📆 Week Number",
            min_value=w_min,
            max_value=16,
            value=(w_min, 16),
            help="Week 9 (2026-09-28) = Night Owl launch",
        )
        weeks = list(range(wk_range[0], wk_range[1] + 1))

    experiment_groups = ["free_delivery", "control"]
    if show_experiment:
        experiment_groups = st.sidebar.multiselect(
            "🧪 Experiment Arm",
            options=["free_delivery", "control"],
            default=["free_delivery", "control"],
        )

    st.sidebar.caption(
        f"Active window: **{date_start} to {date_end} IST**. "
        "Filters update Live SQLite KPIs & charts where applicable. "
        "Fixed store-night overhead and full-cohort statistical tests remain fixed."
    )

    return {
        "cities": tuple(cities),
        "date_start": date_start,
        "date_end": date_end,
        "periods": tuple(periods),
        "hours": tuple(hours),
        "weeks": tuple(weeks),
        "experiment_groups": tuple(experiment_groups),
    }
