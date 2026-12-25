"""Automated validation tests for Phase 3 SQL answers and unit economics reconciliation."""
from __future__ import annotations

import unittest

import pandas as pd

from src.analysis.db_utils import ANALYSIS_REPORTS_DIR, get_readonly_connection, run_sql_file
from src.cleaning.config import RAW_DIR, load_cost_sheet


class TestPhase3Analysis(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.conn = get_readonly_connection()
        cls.cost_sheet = load_cost_sheet(RAW_DIR)
        cls.margin_rate = float(cls.cost_sheet["gross_margin_on_goods"])
        cls.pkg = float(cls.cost_sheet["packaging_cost_per_order"])
        cls.store_fixed_rate = float(cls.cost_sheet["night_store_cost_per_store_per_night_inr"])
        cls.delivered = pd.read_sql_query("SELECT * FROM delivered_orders", cls.conn)
        cls.post = cls.delivered.loc[cls.delivered["is_post_launch"] == 1].copy()
        cls.store_nights = pd.read_sql_query("SELECT * FROM store_nights", cls.conn)
        cls.itt = pd.read_sql_query("SELECT * FROM vw_experiment_itt", cls.conn)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_01_q01_delivered_count_parity(self) -> None:
        sql = run_sql_file(self.conn, "q01_delivered_orders.sql").iloc[0]
        self.assertEqual(int(sql["delivered_orders_all_16w"]), len(self.delivered))
        self.assertEqual(int(sql["post_launch_orders"]), len(self.post))
        self.assertEqual(int(sql["post_launch_night_orders"]), int((self.post["is_night"] == 1).sum()))
        self.assertEqual(int(sql["post_launch_day_orders"]), int((self.post["is_night"] == 0).sum()))

    def test_02_q02_net_gmv_city_reconciles(self) -> None:
        sql = run_sql_file(self.conn, "q02_net_gmv_by_city.sql")
        self.assertEqual(len(sql), 4)
        self.assertEqual(list(sql["city_rank"]), [1, 2, 3, 4])
        self.assertAlmostEqual(sql["net_gmv"].sum(), self.post["net_gmv"].sum(), places=1)
        self.assertAlmostEqual(sql["gross_gmv"].sum(), self.post["gmv"].sum(), places=1)
        self.assertAlmostEqual(sql["refund_gmv_negative"].sum(), self.post["refund_gmv"].sum(), places=1)
        self.assertEqual(int(sql["delivered_orders"].sum()), len(self.post))

    def test_03_q03_q04_q05_q09_parity(self) -> None:
        q3 = run_sql_file(self.conn, "q03_night_order_share.sql").iloc[0]
        exp_share = 100.0 * (self.post["is_night"] == 1).mean()
        self.assertAlmostEqual(q3["night_share_pct"], exp_share, places=3)

        q4 = run_sql_file(self.conn, "q04_aov_night_vs_day.sql").set_index("period")
        q5 = run_sql_file(self.conn, "q05_on_time_pct.sql").set_index("period")
        q9 = run_sql_file(self.conn, "q09_refund_rate.sql").set_index("period")

        for period in ("night", "day"):
            sub = self.post.loc[self.post["period"] == period]
            self.assertAlmostEqual(q4.loc[period, "aov_gross_gmv"], sub["gmv"].mean(), places=2)
            self.assertAlmostEqual(q4.loc[period, "aov_net_gmv"], sub["net_gmv"].mean(), places=2)
            self.assertAlmostEqual(q5.loc[period, "on_time_pct"], 100.0 * sub["is_on_time"].mean(), places=3)
            self.assertAlmostEqual(q9.loc[period, "refunded_gmv_abs"], -sub["refund_gmv"].sum(), places=1)
            self.assertAlmostEqual(
                q9.loc[period, "refund_rate_gmv_pct"],
                100.0 * (-sub["refund_gmv"].sum()) / sub["gmv"].sum(),
                places=3,
            )

    def test_04_q06_unit_economics_reconciliation(self) -> None:
        q6 = run_sql_file(self.conn, "q06_contribution_margin.sql").set_index("period")
        expected_fixed = 896 * self.store_fixed_rate
        self.assertAlmostEqual(self.store_nights["fixed_store_cost"].sum(), expected_fixed, places=2)
        self.assertAlmostEqual(q6.loc["night", "fixed_store_cost_total"], expected_fixed, places=2)
        self.assertAlmostEqual(q6.loc["night", "allocated_store_cost_check"], expected_fixed, places=2)
        self.assertEqual(q6.loc["day", "fixed_store_cost_total"], 0.0)
        self.assertEqual(q6.loc["day", "allocated_store_cost_check"], 0.0)

        for period in ("night", "day"):
            sub = self.post.loc[self.post["period"] == period]
            nr_pre = self.margin_rate * (sub["gmv"].sum() - sub["discount"].sum()) + sub["delivery_fee"].sum()
            nr_adj = self.margin_rate * (sub["net_gmv"].sum() - sub["discount"].sum()) + sub["delivery_fee"].sum()
            scost = expected_fixed if period == "night" else 0.0
            cm_pre = nr_pre - sub["rider_cost"].sum() - self.pkg * len(sub) - scost
            cm_adj = nr_adj - sub["rider_cost"].sum() - self.pkg * len(sub) - scost

            self.assertAlmostEqual(q6.loc[period, "total_cm_pre_refund"], cm_pre, places=1)
            self.assertAlmostEqual(q6.loc[period, "cm_per_order_pre_refund"], cm_pre / len(sub), places=3)
            self.assertAlmostEqual(q6.loc[period, "total_cm_refund_adj"], cm_adj, places=1)
            self.assertAlmostEqual(q6.loc[period, "cm_per_order_refund_adj"], cm_adj / len(sub), places=3)
            # Single-counting refund invariant: pre - adj == 0.22 * |refunds|
            self.assertAlmostEqual(cm_pre - cm_adj, -self.margin_rate * sub["refund_gmv"].sum(), places=4)

    def test_05_q07_city_night_cm_reconciles_to_q06(self) -> None:
        q6 = run_sql_file(self.conn, "q06_contribution_margin.sql").set_index("period")
        q7 = run_sql_file(self.conn, "q07_worst_city_night_cm.sql")
        self.assertEqual(len(q7), 4)
        self.assertEqual(int(q7["store_nights"].sum()), 896)
        self.assertEqual(int(q7["night_orders"].sum()), int(q6.loc["night", "orders"]))
        self.assertAlmostEqual(q7["fixed_store_cost_total"].sum(), 2_060_800.0, places=2)
        self.assertAlmostEqual(q7["total_cm_pre_refund"].sum(), q6.loc["night", "total_cm_pre_refund"], places=0)
        self.assertAlmostEqual(q7["total_cm_refund_adj"].sum(), q6.loc["night", "total_cm_refund_adj"], places=0)
        # Ensure sorted from most negative to least negative.
        self.assertTrue(q7["cm_refund_adj_per_order"].is_monotonic_increasing)

    def test_06_q08_repeat_rate_parity(self) -> None:
        q8 = run_sql_file(self.conn, "q08_night_repeat_rate.sql").iloc[0]
        cnts = self.post.loc[self.post["is_night"] == 1].groupby("customer_id")["order_id"].count()
        self.assertEqual(int(q8["unique_night_customers"]), len(cnts))
        self.assertEqual(int(q8["repeat_customers_2plus"]), int((cnts >= 2).sum()))
        self.assertAlmostEqual(q8["night_repeat_rate_pct"], 100.0 * (cnts >= 2).mean(), places=3)

    def test_07_q10_q11_audit_parity(self) -> None:
        q10 = run_sql_file(self.conn, "q10_duplicates_removed.sql").iloc[0]
        self.assertEqual(int(q10["duplicate_rows_removed"]), 3702)
        self.assertEqual(
            int(q10["exact_duplicates_removed"]) + int(q10["format_or_spelling_duplicates_removed"]) + int(q10["business_conflict_duplicates_removed"]),
            3702,
        )

        q11 = run_sql_file(self.conn, "q11_utc_raw_rows.sql").iloc[0]
        self.assertEqual(int(q11["total_raw_rows_reconciled"]), 340249)
        self.assertEqual(int(q11["raw_rows_stamped_in_utc"]), 102224)

    def test_08_q12_experiment_itt_parity(self) -> None:
        q12 = run_sql_file(self.conn, "q12_experiment_lift.sql").set_index("experiment_group")
        self.assertEqual(int(q12["assigned_users"].sum()), 42000)
        self.assertEqual(int(q12["total_night_orders"].sum()), int((self.post["is_night"] == 1).sum()))
        fd_rate = self.itt.loc[self.itt["experiment_group"] == "free_delivery", "post_launch_night_orders"].mean()
        ct_rate = self.itt.loc[self.itt["experiment_group"] == "control", "post_launch_night_orders"].mean()
        exp_lift = 100.0 * (fd_rate - ct_rate) / ct_rate
        self.assertAlmostEqual(q12.loc["free_delivery", "night_orders_per_assigned_user"], fd_rate, places=5)
        self.assertAlmostEqual(q12.loc["control", "night_orders_per_assigned_user"], ct_rate, places=5)
        self.assertAlmostEqual(q12.loc["free_delivery", "pct_lift_fd_vs_ctrl"], exp_lift, places=3)

    def test_09_breakdowns_sum_consistency(self) -> None:
        city_p = pd.read_csv(ANALYSIS_REPORTS_DIR / "breakdown_city_period.csv")
        hourly = pd.read_csv(ANALYSIS_REPORTS_DIR / "breakdown_hourly.csv")
        weekly = pd.read_csv(ANALYSIS_REPORTS_DIR / "breakdown_weekly.csv")
        freq = pd.read_csv(ANALYSIS_REPORTS_DIR / "breakdown_order_frequency.csv")

        self.assertEqual(int(city_p["orders"].sum()), len(self.post))
        self.assertEqual(len(hourly), 24)
        self.assertEqual(int(hourly.loc[hourly["ist_hour"].isin([4, 5]), "orders"].sum()), 0)
        self.assertEqual(int(hourly["orders"].sum()), len(self.post))
        self.assertEqual(int(weekly["orders"].sum()), len(self.delivered))
        self.assertEqual(int(weekly.loc[weekly["week_num"] >= 9, "orders"].sum()), len(self.post))
        self.assertEqual(int(freq["orders"].sum()), len(self.post))

        sn_perf = pd.read_csv(ANALYSIS_REPORTS_DIR / "store_night_performance.csv")
        self.assertEqual(len(sn_perf), 16)
        self.assertEqual(int(sn_perf["store_nights"].sum()), 896)
        self.assertEqual(int(sn_perf["night_orders"].sum()), int((self.post["is_night"] == 1).sum()))
        self.assertAlmostEqual(float(sn_perf["fixed_store_cost"].sum()), 2_060_800.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
