"""Supplemental operational, unit-economics, and trend breakdowns from SQLite."""
from __future__ import annotations

from pathlib import Path
from typing import Dict

import pandas as pd

from src.analysis.db_utils import (
    ANALYSIS_REPORTS_DIR,
    get_readonly_connection,
    run_sql_file,
)
from src.cleaning.config import DB_PATH, SQL_DIR


def run_breakdowns(
    db_path: Path = DB_PATH,
    sql_dir: Path = SQL_DIR,
    out_dir: Path = ANALYSIS_REPORTS_DIR,
) -> Dict[str, pd.DataFrame]:
    """Run all supplemental SQL & Pandas breakdowns and export CSVs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results: Dict[str, pd.DataFrame] = {}

    conn = get_readonly_connection(db_path)
    try:
        for name, sql_file in [
            ("breakdown_city_period", "breakdown_city_period.sql"),
            ("breakdown_hourly", "breakdown_hourly.sql"),
            ("breakdown_weekly", "breakdown_weekly.sql"),
            ("breakdown_order_frequency", "breakdown_order_frequency.sql"),
        ]:
            df = run_sql_file(conn, sql_file, sql_dir=sql_dir)
            df.to_csv(out_dir / f"{name}.csv", index=False)
            results[name] = df

        # Unit economics reconciliation waterfall (post-launch night vs day vs total)
        ue = pd.read_sql_query(
            """
            SELECT
                period,
                COUNT(*) AS orders,
                SUM(gmv) AS gross_gmv,
                SUM(refund_gmv) AS refund_gmv_negative,
                SUM(net_gmv) AS net_gmv,
                SUM(discount) AS total_discount,
                SUM(delivery_fee) AS delivery_fee_revenue,
                SUM(gross_margin_pre_refund) AS goods_margin_pre_refund,
                SUM(net_revenue_pre_refund) AS net_revenue_pre_refund,
                SUM(gross_margin_refund_adj) AS goods_margin_refund_adj,
                SUM(net_revenue_refund_adj) AS net_revenue_refund_adj,
                SUM(rider_cost) AS rider_cost,
                SUM(packaging_cost) AS packaging_cost,
                SUM(store_night_cost_allocated) AS fixed_night_store_cost,
                SUM(cm_pre_refund_excl_store) AS cm_pre_refund_excl_store,
                SUM(cm_pre_refund) AS cm_pre_refund,
                SUM(cm_refund_adj_excl_store) AS cm_refund_adj_excl_store,
                SUM(cm_refund_adj) AS cm_refund_adj
            FROM delivered_orders
            WHERE is_post_launch = 1
            GROUP BY period
            ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END
            """,
            conn,
        )
        total_row = ue.drop(columns=["period"]).sum(numeric_only=True)
        total_row["period"] = "all_post_launch"
        ue_full = pd.concat([ue, pd.DataFrame([total_row])], ignore_index=True)
        for col in [
            "net_revenue_pre_refund", "net_revenue_refund_adj", "rider_cost",
            "packaging_cost", "fixed_night_store_cost", "cm_pre_refund_excl_store",
            "cm_pre_refund", "cm_refund_adj_excl_store", "cm_refund_adj",
        ]:
            ue_full[f"{col}_per_order"] = (ue_full[col] / ue_full["orders"]).round(4)
        ue_full.to_csv(out_dir / "unit_economics_summary.csv", index=False)
        results["unit_economics_summary"] = ue_full

        # Store-level post-launch night performance (pre-aggregated CTE prevents join fan-out!)
        store_perf = pd.read_sql_query(
            """
            WITH night_agg AS (
                SELECT
                    store_id,
                    ist_date,
                    COUNT(order_id) AS order_cnt,
                    SUM(cm_pre_refund_excl_store) AS cm_pre_excl_store,
                    SUM(cm_refund_adj) AS cm_adj,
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
                ROUND(SUM(sn.fixed_store_cost) / SUM(sn.delivered_night_orders), 2) AS store_cost_per_order,
                ROUND(COALESCE(SUM(na.cm_pre_excl_store), 0.0), 2) AS total_cm_pre_refund_excl_store,
                ROUND(COALESCE(SUM(na.cm_adj), 0.0), 2) AS total_cm_refund_adj,
                ROUND(COALESCE(SUM(na.cm_adj), 0.0) / SUM(sn.delivered_night_orders), 2) AS cm_refund_adj_per_order,
                ROUND(100.0 * COALESCE(SUM(na.on_time_cnt), 0) / SUM(sn.delivered_night_orders), 2) AS on_time_pct
            FROM store_nights sn
            LEFT JOIN night_agg na
                ON sn.store_id = na.store_id
               AND sn.night_date = na.ist_date
            GROUP BY sn.store_id, sn.city
            ORDER BY cm_refund_adj_per_order ASC
            """,
            conn,
        )
        store_perf.to_csv(out_dir / "store_night_performance.csv", index=False)
        results["store_night_performance"] = store_perf

        # Promo code usage breakdown post-launch
        promo = pd.read_sql_query(
            """
            SELECT
                period,
                COALESCE(promo_code, 'NONE') AS promo_code,
                COUNT(*) AS orders,
                ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY period), 2) AS order_share_pct,
                ROUND(AVG(gmv), 2) AS aov_gross_gmv,
                ROUND(AVG(discount), 2) AS avg_discount,
                ROUND(SUM(discount), 2) AS total_discount,
                ROUND(AVG(delivery_fee), 2) AS avg_delivery_fee,
                ROUND(AVG(cm_refund_adj), 2) AS avg_cm_refund_adj
            FROM delivered_orders
            WHERE is_post_launch = 1
            GROUP BY period, COALESCE(promo_code, 'NONE')
            ORDER BY CASE period WHEN 'night' THEN 1 ELSE 2 END, orders DESC
            """,
            conn,
        )
        promo.to_csv(out_dir / "promo_code_breakdown.csv", index=False)
        results["promo_code_breakdown"] = promo

        # Audit comparison: refund attributed by parent order timestamp vs raw refund event timestamp
        ref_cmp = pd.read_sql_query(
            """
            SELECT
                'parent_order_timestamp' AS attribution_basis,
                CASE WHEN parent_is_post_launch = 0 THEN 'pre_launch'
                     WHEN parent_is_night = 1 THEN 'post_launch_night'
                     ELSE 'post_launch_day' END AS segment,
                COUNT(*) AS refund_rows,
                ROUND(-SUM(refund_gmv), 2) AS refunded_gmv_abs
            FROM refunds
            GROUP BY 1, 2
            UNION ALL
            SELECT
                'refund_event_timestamp' AS attribution_basis,
                CASE WHEN refund_event_date < '2026-09-28' THEN 'pre_launch'
                     WHEN refund_event_hour IN (0, 1, 2, 3) THEN 'post_launch_night'
                     ELSE 'post_launch_day' END AS segment,
                COUNT(*) AS refund_rows,
                ROUND(-SUM(refund_gmv), 2) AS refunded_gmv_abs
            FROM refunds
            GROUP BY 1, 2
            ORDER BY attribution_basis, segment
            """,
            conn,
        )
        ref_cmp.to_csv(out_dir / "refund_attribution_comparison.csv", index=False)
        results["refund_attribution_comparison"] = ref_cmp
    finally:
        conn.close()

    return results
