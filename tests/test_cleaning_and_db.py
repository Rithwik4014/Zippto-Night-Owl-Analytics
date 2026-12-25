"""Automated validation tests for Phase 2 cleaning pipeline and SQLite database."""
from __future__ import annotations

import json
import sqlite3
import unittest

import pandas as pd

from src.cleaning.config import (
    CANONICAL_CITIES,
    DB_PATH,
    EXPECTED_NIGHT_ENABLED_STORES,
    EXPECTED_POST_LAUNCH_NIGHTS,
    EXPECTED_STORE_NIGHTS,
    EXPECTED_TOTAL_ASSIGNED_USERS,
    MANIFEST_PATH,
    POST_LAUNCH_END_DATE,
    POST_LAUNCH_START_DATE,
    PROCESSED_DIR,
    RAW_DIR,
    load_cost_sheet,
)
from src.cleaning.copy_raw import verify_raw_manifest


class TestZipptoCleaningAndDB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cost_sheet = load_cost_sheet(RAW_DIR)
        cls.margin_rate = float(cls.cost_sheet["gross_margin_on_goods"])
        cls.packaging_cost = float(cls.cost_sheet["packaging_cost_per_order"])
        cls.night_store_cost = float(cls.cost_sheet["night_store_cost_per_store_per_night_inr"])
        cls.summary = json.loads((PROCESSED_DIR / "cleaning_audit_summary.json").read_text(encoding="utf-8"))
        cls.conn = sqlite3.connect(DB_PATH)
        cls.conn.execute("PRAGMA foreign_keys = ON;")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.conn.close()

    def test_01_raw_manifest_and_source_integrity(self) -> None:
        self.assertTrue(verify_raw_manifest(MANIFEST_PATH))

    def test_02_row_count_conservation(self) -> None:
        raw_rows = self.summary["raw_orders_rows"]
        delivered = self.conn.execute("SELECT COUNT(*) FROM delivered_orders").fetchone()[0]
        refunds = self.conn.execute("SELECT COUNT(*) FROM refunds").fetchone()[0]
        cancelled = self.conn.execute("SELECT COUNT(*) FROM cancelled_orders").fetchone()[0]
        test_rm = self.conn.execute("SELECT COUNT(*) FROM test_orders_removed").fetchone()[0]
        dups_rm = self.conn.execute("SELECT COUNT(*) FROM duplicate_audit_log WHERE is_retained = 0").fetchone()[0]
        self.assertEqual(delivered + refunds + cancelled + test_rm + dups_rm, raw_rows)

    def test_03_no_duplicate_primary_keys(self) -> None:
        for table, pk in [
            ("delivered_orders", "order_id"),
            ("refunds", "refund_order_id"),
            ("refunds", "base_order_id"),
            ("cancelled_orders", "order_id"),
            ("dim_customers", "customer_id"),
            ("dim_experiment_assignment", "customer_id"),
            ("dim_stores", "store_id"),
            ("dim_riders", "rider_id"),
        ]:
            dup_cnt = self.conn.execute(
                f"SELECT COUNT(*) - COUNT(DISTINCT {pk}) FROM {table}"
            ).fetchone()[0]
            self.assertEqual(dup_cnt, 0, f"Duplicate {pk} in {table}")

    def test_04_duplicate_audit_log_completeness(self) -> None:
        # Every duplicate group must have exactly 1 retained row and >=1 discarded row.
        bad_groups = self.conn.execute(
            """
            SELECT order_id, SUM(is_retained) AS retained_cnt, COUNT(*) AS total_cnt
            FROM duplicate_audit_log
            GROUP BY order_id
            HAVING retained_cnt != 1 OR total_cnt < 2
            """
        ).fetchall()
        self.assertEqual(bad_groups, [])

        conflicts = self.conn.execute(
            "SELECT COUNT(*) FROM duplicate_audit_log WHERE dup_type = 'business_field_conflict'"
        ).fetchone()[0]
        self.assertEqual(conflicts, 0)

        removed_cnt = self.conn.execute(
            "SELECT COUNT(*) FROM duplicate_audit_log WHERE is_retained = 0"
        ).fetchone()[0]
        self.assertEqual(removed_cnt, 3702)

    def test_05_city_normalization_and_consistency(self) -> None:
        for table in ("delivered_orders", "refunds", "cancelled_orders"):
            cities = {r[0] for r in self.conn.execute(f"SELECT DISTINCT city FROM {table}").fetchall()}
            self.assertEqual(cities, set(CANONICAL_CITIES))

        for join_tbl, fk in [("dim_stores", "store_id"), ("dim_riders", "rider_id"), ("dim_customers", "customer_id")]:
            mismatches = self.conn.execute(
                f"""
                SELECT COUNT(*) FROM delivered_orders d
                JOIN {join_tbl} x ON d.{fk} = x.{fk}
                WHERE d.city != x.city
                """
            ).fetchone()[0]
            self.assertEqual(mismatches, 0, f"City mismatch vs {join_tbl}")

    def test_06_timestamps_utc_count_and_night_window(self) -> None:
        raw_orders = pd.read_csv(RAW_DIR / "orders.csv", usecols=["source_system"])
        raw_utc_cnt = int((raw_orders["source_system"] == "legacy_pos").sum())
        self.assertEqual(self.summary["utc_raw_rows"], raw_utc_cnt)

        # Delivered orders span 2026-08-03 to 2026-11-22 IST, zero night orders on day-only stores.
        min_dt, max_dt = self.conn.execute(
            "SELECT MIN(ist_date), MAX(ist_date) FROM delivered_orders"
        ).fetchone()
        self.assertEqual(min_dt, "2026-08-03")
        self.assertEqual(max_dt, "2026-11-22")

        invalid_night = self.conn.execute(
            "SELECT COUNT(*) FROM delivered_orders WHERE is_night = 1 AND store_night_enabled = 0"
        ).fetchone()[0]
        self.assertEqual(invalid_night, 0)

        pre_launch_night = self.conn.execute(
            "SELECT COUNT(*) FROM delivered_orders WHERE is_night = 1 AND is_post_launch = 0"
        ).fetchone()[0]
        self.assertEqual(pre_launch_night, 0)

        # Check period & night flag consistency with ist_hour.
        bad_flag = self.conn.execute(
            """
            SELECT COUNT(*) FROM delivered_orders
            WHERE (ist_hour IN (0, 1, 2, 3) AND (is_night != 1 OR period != 'night'))
               OR (ist_hour NOT IN (0, 1, 2, 3) AND (is_night != 0 OR period != 'day'))
            """
        ).fetchone()[0]
        self.assertEqual(bad_flag, 0)

    def test_07_test_orders_excluded(self) -> None:
        for table in ("delivered_orders", "refunds", "cancelled_orders"):
            qa_cnt = self.conn.execute(
                f"SELECT COUNT(*) FROM {table} WHERE customer_id = 'C_TEST_QA'"
            ).fetchone()[0]
            self.assertEqual(qa_cnt, 0)
        disc_gt_gmv = self.conn.execute(
            "SELECT COUNT(*) FROM delivered_orders WHERE discount > gmv"
        ).fetchone()[0]
        self.assertEqual(disc_gt_gmv, 0)

    def test_08_refund_attribution_and_no_double_counting(self) -> None:
        # 100% match with parent order attributes & event time >= placement time.
        bad_parent = self.conn.execute(
            """
            SELECT COUNT(*) FROM refunds r
            JOIN delivered_orders d ON r.base_order_id = d.order_id
            WHERE r.parent_order_at_ist != d.created_at_ist
               OR r.parent_is_night != d.is_night
               OR r.parent_is_post_launch != d.is_post_launch
               OR r.refund_event_at_ist < d.created_at_ist
               OR ABS(r.refund_gmv - d.refund_gmv) > 1e-6
               OR d.has_refund != 1
            """
        ).fetchone()[0]
        self.assertEqual(bad_parent, 0)

        # Exact refund sum parity (no double counting).
        sum_r = self.conn.execute("SELECT SUM(refund_gmv) FROM refunds").fetchone()[0]
        sum_d = self.conn.execute("SELECT SUM(refund_gmv) FROM delivered_orders").fetchone()[0]
        self.assertAlmostEqual(sum_r, sum_d, places=6)

        # Check margin delta == 0.22 * |refunds| across ALL delivered orders.
        cm_diff = self.conn.execute(
            "SELECT SUM(cm_pre_refund - cm_refund_adj) FROM delivered_orders"
        ).fetchone()[0]
        self.assertAlmostEqual(cm_diff, -self.margin_rate * sum_r, places=5)

    def test_09_store_nights_fixed_cost_reconciliation(self) -> None:
        n_rows, min_d, max_d, n_stores, total_fixed = self.conn.execute(
            "SELECT COUNT(*), MIN(night_date), MAX(night_date), COUNT(DISTINCT store_id), SUM(fixed_store_cost) FROM store_nights"
        ).fetchone()
        self.assertEqual(n_rows, EXPECTED_STORE_NIGHTS)
        self.assertEqual(min_d, POST_LAUNCH_START_DATE)
        self.assertEqual(max_d, POST_LAUNCH_END_DATE)
        self.assertEqual(n_stores, EXPECTED_NIGHT_ENABLED_STORES)
        expected_fixed = EXPECTED_STORE_NIGHTS * self.night_store_cost
        self.assertAlmostEqual(total_fixed, expected_fixed, places=2)
        self.assertAlmostEqual(expected_fixed, 2_060_800.0, places=2)

        sum_alloc = self.conn.execute(
            "SELECT SUM(store_night_cost_allocated) FROM delivered_orders"
        ).fetchone()[0]
        self.assertAlmostEqual(sum_alloc, expected_fixed, places=4)

        day_alloc = self.conn.execute(
            "SELECT SUM(store_night_cost_allocated) FROM delivered_orders WHERE is_night = 0 OR is_post_launch = 0"
        ).fetchone()[0]
        self.assertEqual(day_alloc, 0.0)

    def test_10_cost_and_margin_formulas(self) -> None:
        rows = self.conn.execute(
            """
            SELECT d.gmv, d.discount, d.delivery_fee, d.refund_gmv, d.net_gmv,
                   d.rider_cost, rc.rider_cost_per_order, d.packaging_cost,
                   d.store_night_cost_allocated,
                   d.net_revenue_pre_refund, d.cm_pre_refund,
                   d.net_revenue_refund_adj, d.cm_refund_adj
            FROM delivered_orders d
            JOIN dim_cost_rider_by_hour rc ON d.ist_hour = rc.hour
            WHERE d.has_refund = 1 AND d.is_post_launch = 1
            LIMIT 50
            """
        ).fetchall()
        self.assertGreater(len(rows), 0)
        for (gmv, disc, dfee, rgmv, ngmv, rcost, rc_ref, pcost, scost,
             nr_pre, cm_pre, nr_adj, cm_adj) in rows:
            self.assertAlmostEqual(rcost, rc_ref, places=6)
            self.assertAlmostEqual(pcost, self.packaging_cost, places=6)
            self.assertAlmostEqual(ngmv, gmv + rgmv, places=6)
            exp_nr_pre = self.margin_rate * (gmv - disc) + dfee
            exp_cm_pre = exp_nr_pre - rc_ref - self.packaging_cost - scost
            exp_nr_adj = self.margin_rate * (ngmv - disc) + dfee
            exp_cm_adj = exp_nr_adj - rc_ref - self.packaging_cost - scost
            self.assertAlmostEqual(nr_pre, exp_nr_pre, places=6)
            self.assertAlmostEqual(cm_pre, exp_cm_pre, places=6)
            self.assertAlmostEqual(nr_adj, exp_nr_adj, places=6)
            self.assertAlmostEqual(cm_adj, exp_cm_adj, places=6)

    def test_11_sqlite_foreign_keys_and_itt_view(self) -> None:
        fk_violations = self.conn.execute("PRAGMA foreign_key_check;").fetchall()
        self.assertEqual(fk_violations, [])

        itt_total, itt_zero_orders = self.conn.execute(
            """
            SELECT COUNT(*), SUM(CASE WHEN post_launch_night_orders = 0 THEN 1 ELSE 0 END)
            FROM vw_experiment_itt
            """
        ).fetchone()
        self.assertEqual(itt_total, EXPECTED_TOTAL_ASSIGNED_USERS)
        self.assertGreater(itt_zero_orders, 0)

        # Ensure every CSV matches its SQLite table row count.
        for table, csv_name in [
            ("delivered_orders", "delivered_orders.csv"),
            ("refunds", "refunds.csv"),
            ("cancelled_orders", "cancelled_orders.csv"),
            ("test_orders_removed", "test_orders_removed.csv"),
            ("duplicate_audit_log", "duplicate_audit_log.csv"),
            ("store_nights", "store_nights.csv"),
        ]:
            sql_cnt = self.conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            csv_cnt = len(pd.read_csv(PROCESSED_DIR / csv_name, usecols=[0]))
            self.assertEqual(sql_cnt, csv_cnt, f"Row count mismatch for {table}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
