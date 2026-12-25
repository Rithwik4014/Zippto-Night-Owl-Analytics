"""Automated tests for dashboard data queries, parity, ITT integrity, PII safety, and UI smoke tests."""
from __future__ import annotations

import unittest
from pathlib import Path

from unittest.mock import patch

import pandas as pd
import plotly.graph_objects as go

from dashboard.charts import (
    chart_city_profitability,
    chart_city_treatment_effects,
    chart_cm_waterfall,
    chart_data_reconciliation_funnel,
    chart_experiment_arm_comparison,
    chart_fee_lift_heatmap,
    chart_hourly_trends,
    chart_night_vs_day_comparison,
    chart_refund_attribution,
    chart_store_breakeven,
    chart_weekly_novelty_trend,
)
from dashboard.data_loader import (
    FORBIDDEN_PII_COLUMNS,
    has_live_sqlite,
    load_cleaning_audit,
    load_demo_city_night_economics,
    load_demo_experiment_itt,
    load_demo_hourly,
    load_demo_period_kpis,
    load_experiment_summary,
    load_static_csv,
    query_filtered_city_night_economics,
    query_filtered_experiment_itt,
    query_filtered_hourly,
    query_filtered_period_kpis,
    query_filtered_store_nights,
    query_filtered_weekly,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class TestDashboardDataAndParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.live = has_live_sqlite()
        cls.q06 = load_static_csv("analysis", "q06_contribution_margin.csv").set_index("period")
        cls.q07 = load_static_csv("analysis", "q07_worst_city_night_cm.csv")
        cls.q12 = load_static_csv("analysis", "q12_experiment_lift.csv").set_index("experiment_group")
        cls.exp_summary = load_experiment_summary()

    def _assert_no_pii(self, df: pd.DataFrame) -> None:
        leaked = FORBIDDEN_PII_COLUMNS.intersection(set(df.columns))
        self.assertEqual(leaked, set(), f"PII columns exposed: {leaked}")

    def test_01_live_sqlite_period_kpis_reconcile_with_phase3(self) -> None:
        if not self.live:
            self.skipTest("SQLite DB not present")
        df = query_filtered_period_kpis()
        self._assert_no_pii(df)
        idx = df.set_index("period")
        for period in ("night", "day"):
            self.assertEqual(int(idx.loc[period, "orders"]), int(self.q06.loc[period, "orders"]))
            self.assertAlmostEqual(float(idx.loc[period, "gross_gmv"]), float(self.q06.loc[period, "gross_gmv"]), places=1)
            self.assertAlmostEqual(float(idx.loc[period, "net_gmv"]), float(self.q06.loc[period, "net_gmv"]), places=1)
            self.assertAlmostEqual(float(idx.loc[period, "cm_refund_adj"]), float(self.q06.loc[period, "total_cm_refund_adj"]), places=1)
            self.assertAlmostEqual(float(idx.loc[period, "allocated_store_cost"]), float(self.q06.loc[period, "fixed_store_cost_total"]), places=1)

    def test_02_experiment_itt_retains_zero_order_users_and_no_fixed_cost(self) -> None:
        if not self.live:
            self.skipTest("SQLite DB not present")
        itt = query_filtered_experiment_itt()
        self._assert_no_pii(itt)
        self.assertEqual(int(itt["assigned_users"].sum()), 42_000)
        idx = itt.set_index("experiment_group")
        for arm in ("free_delivery", "control"):
            self.assertEqual(int(idx.loc[arm, "assigned_users"]), int(self.q12.loc[arm, "assigned_users"]))
            self.assertEqual(int(idx.loc[arm, "total_night_orders"]), int(self.q12.loc[arm, "total_night_orders"]))
            self.assertAlmostEqual(
                float(idx.loc[arm, "orders_per_assigned_user"]),
                float(self.q12.loc[arm, "night_orders_per_assigned_user"]),
                places=5,
            )
            self.assertGreater(int(idx.loc[arm, "zero_order_users"]), 0)

        # Verify causal variable CM matches Phase 4 (fixed store cost excluded!).
        self.assertAlmostEqual(
            float(idx.loc["free_delivery", "var_cm_adj_per_assigned_user"]),
            float(self.exp_summary["var_cm_causal_itt"]["mean_treat"]),
            places=4,
        )
        self.assertAlmostEqual(
            float(idx.loc["control", "var_cm_adj_per_assigned_user"]),
            float(self.exp_summary["var_cm_causal_itt"]["mean_ctrl"]),
            places=4,
        )

        # Filtering by city must keep ALL assigned users of that city (never drop 0-order users!).
        city_te = load_static_csv("experiment", "city_treatment_effects.csv").set_index("city")
        itt_blr = query_filtered_experiment_itt(cities=["Bengaluru"]).set_index("experiment_group")
        self.assertEqual(int(itt_blr.loc["free_delivery", "assigned_users"]), int(city_te.loc["Bengaluru", "assigned_fd"]))
        self.assertEqual(int(itt_blr.loc["control", "assigned_users"]), int(city_te.loc["Bengaluru", "assigned_ctrl"]))

    def test_03_filters_preserve_denominators_and_sums(self) -> None:
        if not self.live:
            self.skipTest("SQLite DB not present")
        hourly = query_filtered_hourly()
        self._assert_no_pii(hourly)
        self.assertEqual(len(hourly), 24)
        self.assertEqual(int(hourly["orders"].sum()), int(self.q06["orders"].sum()))
        self.assertEqual(int(hourly.loc[hourly["ist_hour"].isin([4, 5]), "orders"].sum()), 0)

        city_n = query_filtered_city_night_economics()
        self._assert_no_pii(city_n)
        self.assertEqual(int(city_n["night_orders"].sum()), int(self.q06.loc["night", "orders"]))
        self.assertAlmostEqual(float(city_n["fixed_store_cost"].sum()), 2_060_800.0, places=2)

        # Filtering to a single experiment arm must NOT shrink fixed_store_cost on city_night.
        city_fd = query_filtered_city_night_economics(experiment_groups=["free_delivery"])
        self.assertAlmostEqual(float(city_fd["fixed_store_cost"].sum()), 2_060_800.0, places=2)
        self.assertEqual(int(city_fd["night_orders"].sum()), 15_754)

        sn = query_filtered_store_nights()
        self._assert_no_pii(sn)
        self.assertEqual(int(sn["store_nights"].sum()), 896)

        wk = query_filtered_weekly()
        self._assert_no_pii(wk)
        self.assertEqual(int(wk["orders"].sum()), 316_981)

    def test_04_all_plotly_chart_builders_return_figures(self) -> None:
        if self.live:
            period_df = query_filtered_period_kpis()
            hourly_df = query_filtered_hourly()
            city_n = query_filtered_city_night_economics()
            itt_df = query_filtered_experiment_itt()
            store_df = query_filtered_store_nights()
        else:
            self.skipTest("SQLite DB required for full chart builder test")

        wk_te = load_static_csv("experiment", "weekly_treatment_effects.csv")
        city_te = load_static_csv("experiment", "city_treatment_effects.csv")
        sens = load_static_csv("experiment", "fee_lift_sensitivity.csv")
        ref_cmp = load_static_csv("analysis", "refund_attribution_comparison.csv")
        audit = load_cleaning_audit()

        figs = [
            chart_night_vs_day_comparison(period_df),
            chart_cm_waterfall(1000, 200, -50, 400, 70, 500),
            chart_hourly_trends(hourly_df),
            chart_city_profitability(city_n),
            chart_store_breakeven(store_df),
            chart_experiment_arm_comparison(itt_df),
            chart_weekly_novelty_trend(wk_te),
            chart_city_treatment_effects(city_te),
            chart_fee_lift_heatmap(sens),
            chart_refund_attribution(ref_cmp),
            chart_data_reconciliation_funnel(340249, 3702, 900, 8661, 10005, 316981),
        ]
        for fig in figs:
            self.assertIsInstance(fig, go.Figure)
            self.assertGreater(len(fig.data), 0)

    def test_05_streamlit_apptest_all_pages_render_cleanly(self) -> None:
        from streamlit.testing.v1 import AppTest

        pages = [
            PROJECT_ROOT / "dashboard" / "app.py",
            PROJECT_ROOT / "dashboard" / "pages" / "1_Night_Time_Economics.py",
            PROJECT_ROOT / "dashboard" / "pages" / "2_Free_Delivery_Experiment.py",
            PROJECT_ROOT / "dashboard" / "pages" / "3_Data_Quality.py",
            PROJECT_ROOT / "dashboard" / "pages" / "4_Business_Questions.py",
        ]
        for page in pages:
            at = AppTest.from_file(str(page), default_timeout=30)
            at.run()
            self.assertEqual(len(at.exception), 0, f"Exception on {page.name}: {at.exception}")
            self.assertEqual(len(at.error), 0, f"Error element on {page.name}: {at.error}")

    def test_06_demo_mode_schemas_match_live_sqlite_and_values_reconcile(self) -> None:
        demo_p = load_demo_period_kpis()
        demo_c = load_demo_city_night_economics()
        demo_h = load_demo_hourly()
        demo_e = load_demo_experiment_itt()

        for df in (demo_p, demo_c, demo_h, demo_e):
            self._assert_no_pii(df)

        # Regression: delivery_fee must exist in Demo Mode period KPIs (fixes KeyError in app.py)
        self.assertIn("delivery_fee", demo_p.columns)
        self.assertIn("allocated_store_cost", demo_p.columns)
        self.assertIn("var_cm_refund_adj_per_order", demo_c.columns)

        if not self.live:
            return

        live_p = query_filtered_period_kpis().set_index("period")
        dp_idx = demo_p.set_index("period")
        for col in [
            "orders", "gross_gmv", "refund_gmv_negative", "net_gmv",
            "delivery_fee", "goods_margin_pre_refund", "goods_margin_refund_adj",
            "rider_cost", "packaging_cost", "allocated_store_cost",
            "cm_pre_refund", "cm_refund_adj", "on_time_orders", "refunded_orders",
        ]:
            self.assertIn(col, dp_idx.columns)
            for period in ("night", "day"):
                self.assertAlmostEqual(
                    float(dp_idx.loc[period, col]),
                    float(live_p.loc[period, col]),
                    places=1,
                    msg=f"Demo vs Live mismatch on period={period}, col={col}",
                )

        # City night economics: verify refund-adjusted variable CM matches Live SQLite (not pre-refund!)
        live_c = query_filtered_city_night_economics().set_index("city")
        dc_idx = demo_c.set_index("city")
        for city in live_c.index:
            self.assertEqual(int(dc_idx.loc[city, "night_orders"]), int(live_c.loc[city, "night_orders"]))
            self.assertEqual(int(dc_idx.loc[city, "store_nights"]), int(live_c.loc[city, "store_nights"]))
            self.assertAlmostEqual(
                float(dc_idx.loc[city, "var_cm_refund_adj_per_order"]),
                float(live_c.loc[city, "var_cm_refund_adj_per_order"]),
                places=1,
            )
            self.assertAlmostEqual(
                float(dc_idx.loc[city, "cm_refund_adj_per_order"]),
                float(live_c.loc[city, "cm_refund_adj_per_order"]),
                places=1,
            )

        # Hourly & experiment ITT Demo Mode parity
        self.assertEqual(len(demo_h), 24)
        self.assertEqual(int(demo_h["orders"].sum()), int(query_filtered_hourly()["orders"].sum()))

        live_e = query_filtered_experiment_itt().set_index("experiment_group")
        de_idx = demo_e.set_index("experiment_group")
        for arm in ("free_delivery", "control"):
            self.assertEqual(int(de_idx.loc[arm, "assigned_users"]), int(live_e.loc[arm, "assigned_users"]))
            self.assertEqual(int(de_idx.loc[arm, "total_night_orders"]), int(live_e.loc[arm, "total_night_orders"]))
            self.assertAlmostEqual(
                float(de_idx.loc[arm, "var_cm_adj_per_assigned_user"]),
                float(live_e.loc[arm, "var_cm_adj_per_assigned_user"]),
                places=3,
            )

    def test_07_streamlit_apptest_all_pages_render_in_demo_mode(self) -> None:
        from streamlit.testing.v1 import AppTest

        pages = [
            PROJECT_ROOT / "dashboard" / "app.py",
            PROJECT_ROOT / "dashboard" / "pages" / "1_Night_Time_Economics.py",
            PROJECT_ROOT / "dashboard" / "pages" / "2_Free_Delivery_Experiment.py",
            PROJECT_ROOT / "dashboard" / "pages" / "3_Data_Quality.py",
            PROJECT_ROOT / "dashboard" / "pages" / "4_Business_Questions.py",
        ]
        # Force Demo Mode (simulating Streamlit Community Cloud without local SQLite DB)
        with patch("dashboard.data_loader.has_live_sqlite", return_value=False):
            for page in pages:
                at = AppTest.from_file(str(page), default_timeout=30)
                at.run()
                self.assertEqual(len(at.exception), 0, f"Demo Mode exception on {page.name}: {at.exception}")
                self.assertEqual(len(at.error), 0, f"Demo Mode error element on {page.name}: {at.error}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
