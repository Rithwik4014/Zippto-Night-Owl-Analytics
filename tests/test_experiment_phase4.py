"""Automated statistical validation tests for Phase 4 experiment evaluation."""
from __future__ import annotations

import json
import unittest

import pandas as pd
from scipy import stats

from src.analysis.db_utils import get_readonly_connection, run_sql_file
from src.experiments.evaluate_experiment import EXPERIMENT_REPORTS_DIR


class TestPhase4Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.conn = get_readonly_connection()
        cls.user_itt = run_sql_file(cls.conn, "exp_user_level_itt.sql")
        cls.q12 = run_sql_file(cls.conn, "q12_experiment_lift.sql").set_index("experiment_group")
        cls.summary = json.loads((EXPERIMENT_REPORTS_DIR / "experiment_summary.json").read_text(encoding="utf-8"))
        cls.itt_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "itt_user_metrics_comparison.csv")
        cls.weekly_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "weekly_treatment_effects.csv")
        cls.city_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "city_treatment_effects.csv")
        cls.boot_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "bootstrap_cis.csv")
        cls.breakeven_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "breakeven_matrix.csv")
        cls.mov_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "mov_threshold_analysis.csv")
        cls.ord_df = pd.read_csv(EXPERIMENT_REPORTS_DIR / "order_level_cluster_robust.csv")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_01_itt_denominator_and_metric_verification(self) -> None:
        self.assertEqual(len(self.user_itt), 42_000)
        mv = self.summary["metric_verification"]
        self.assertEqual(mv["free_delivery"]["assigned_users"], 21_098)
        self.assertEqual(mv["control"]["assigned_users"], 20_902)
        self.assertEqual(mv["free_delivery"]["total_night_orders"], 15_754)
        self.assertEqual(mv["control"]["total_night_orders"], 13_589)
        self.assertEqual(mv["free_delivery"]["unique_ordering_customers"], 4_542)
        self.assertEqual(mv["control"]["unique_ordering_customers"], 4_426)
        self.assertEqual(
            mv["free_delivery"]["unique_ordering_customers"] + mv["free_delivery"]["zero_order_users"],
            21_098,
        )
        # Reconcile directly to Phase 3 Q12 SQL output
        self.assertAlmostEqual(
            mv["free_delivery"]["orders_per_assigned_user"],
            float(self.q12.loc["free_delivery", "night_orders_per_assigned_user"]),
            places=5,
        )
        self.assertAlmostEqual(
            mv["control"]["orders_per_assigned_user"],
            float(self.q12.loc["control", "night_orders_per_assigned_user"]),
            places=5,
        )

    def test_02_srm_chisquare_exactness(self) -> None:
        srm = self.summary["srm_overall"]
        chi2_ref, p_ref = stats.chisquare([21_098, 20_902], [21_000, 21_000])
        self.assertAlmostEqual(srm["chi2_stat"], float(chi2_ref), places=3)
        self.assertAlmostEqual(srm["p_value"], float(p_ref), places=6)
        self.assertEqual(srm["total_assigned"], 42_000)

    def test_03_ci_bounds_and_p_values_valid(self) -> None:
        for _, row in self.itt_df.iterrows():
            self.assertLessEqual(row["ci_95_low"], row["diff_treat_minus_ctrl"])
            self.assertGreaterEqual(row["ci_95_high"], row["diff_treat_minus_ctrl"])
            self.assertTrue(0.0 <= row["p_value"] <= 1.0)
            self.assertTrue(0.0 <= row["p_value_holm"] <= 1.0)
            self.assertGreaterEqual(row["p_value_holm"], row["p_value"] - 1e-12)

        for _, row in self.ord_df.iterrows():
            self.assertLessEqual(row["ci_95_low"], row["diff_treat_minus_ctrl"])
            self.assertGreaterEqual(row["ci_95_high"], row["diff_treat_minus_ctrl"])
            self.assertTrue(0.0 <= row["p_value"] <= 1.0)

    def test_04_bootstrap_matches_analytic_direction(self) -> None:
        p_itt = self.summary["primary_itt"]
        b_ord = self.boot_df.loc[self.boot_df["metric"] == "Night orders / assigned user"].iloc[0]
        self.assertLessEqual(b_ord["boot_ci_95_low"], p_itt["diff_treat_minus_ctrl"])
        self.assertGreaterEqual(b_ord["boot_ci_95_high"], p_itt["diff_treat_minus_ctrl"])

        cm_var = self.summary["var_cm_causal_itt"]
        b_cm = self.boot_df.loc[self.boot_df["metric"] == "Night var CM refund-adj / user excl. store (₹)"].iloc[0]
        self.assertLessEqual(b_cm["boot_ci_95_low"], cm_var["diff_treat_minus_ctrl"])
        self.assertGreaterEqual(b_cm["boot_ci_95_high"], cm_var["diff_treat_minus_ctrl"])

    def test_05_weekly_and_city_sums_reconcile(self) -> None:
        self.assertEqual(len(self.weekly_df), 8)
        self.assertEqual(int(self.weekly_df["fd_orders"].sum()), 15_754)
        self.assertEqual(int(self.weekly_df["ctrl_orders"].sum()), 13_589)

        self.assertEqual(len(self.city_df), 4)
        self.assertEqual(int(self.city_df["assigned_fd"].sum()), 21_098)
        self.assertEqual(int(self.city_df["assigned_ctrl"].sum()), 20_902)

    def test_06_breakeven_and_mov_invariants(self) -> None:
        # At ₹25 fee and ₹58 rider cost, breakeven lift vs ₹25 fee must be exactly 0.0%.
        row_25 = self.breakeven_df.loc[
            (self.breakeven_df["rider_cost_per_order_inr"] == 58.0)
            & (self.breakeven_df["delivery_fee_inr"] == 25.0)
        ].iloc[0]
        self.assertAlmostEqual(row_25["breakeven_lift_vs_25_fee_pct"], 0.0, places=2)
        # Verify fixed store-night breakeven = 2300 / var_cm_per_order
        self.assertAlmostEqual(
            row_25["breakeven_orders_per_store_night"],
            2300.0 / row_25["var_cm_per_order_inr"],
            delta=0.05,
        )
        # MOV qualifying share must be monotonically non-increasing with threshold.
        self.assertTrue(self.mov_df.sort_values("mov_threshold_inr")["qualifying_share_pct"].is_monotonic_decreasing)
        self.assertAlmostEqual(
            float(self.mov_df.loc[self.mov_df["mov_threshold_inr"] == 0, "qualifying_share_pct"].iloc[0]),
            100.0,
            places=2,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
