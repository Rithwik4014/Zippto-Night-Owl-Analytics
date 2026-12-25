"""Build the normalized SQLite database from verified raw dimensions and cleaned CSVs."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict

import pandas as pd

from src.cleaning.config import (
    DB_PATH,
    PROCESSED_DIR,
    RAW_DIR,
    SCHEMA_SQL_PATH,
    load_cost_sheet,
)
from src.cleaning.copy_raw import verify_raw_manifest


def _load_df_to_table(conn: sqlite3.Connection, df: pd.DataFrame, table: str) -> int:
    # Ensure pandas NaN converts to SQL NULL cleanly.
    df.to_sql(table, conn, if_exists="append", index=False)
    cur = conn.execute(f"SELECT COUNT(*) FROM {table}")
    return int(cur.fetchone()[0])


def build_sqlite_db(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    db_path: Path = DB_PATH,
    schema_sql_path: Path = SCHEMA_SQL_PATH,
) -> Dict[str, int]:
    """Rebuild SQLite DB cleanly with PK/FK constraints, indexes, and ITT view."""
    verify_raw_manifest(raw_dir / "manifest.json")

    tmp_db = db_path.with_suffix(".db.tmp")
    if tmp_db.exists():
        tmp_db.unlink()

    schema_sql = schema_sql_path.read_text(encoding="utf-8")
    cost_sheet = load_cost_sheet(raw_dir)

    conn = sqlite3.connect(tmp_db)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        counts: Dict[str, int] = {}

        # 1. Cost parameters
        cost_rows = pd.DataFrame(
            [{"param_name": str(k), "param_value": json.dumps(v) if isinstance(v, (dict, list)) else str(v)}
             for k, v in cost_sheet.items()]
        )
        counts["cost_parameters"] = _load_df_to_table(conn, cost_rows, "cost_parameters")

        # 2. Dimensions (read from verified raw copies)
        counts["dim_cost_rider_by_hour"] = _load_df_to_table(
            conn, pd.read_csv(raw_dir / "cost_rider_by_hour.csv"), "dim_cost_rider_by_hour"
        )
        stores = pd.read_csv(raw_dir / "stores.csv")
        stores["night_enabled"] = stores["night_enabled"].astype(bool).astype(int)
        counts["dim_stores"] = _load_df_to_table(conn, stores, "dim_stores")

        counts["dim_riders"] = _load_df_to_table(
            conn, pd.read_csv(raw_dir / "riders.csv"), "dim_riders"
        )
        counts["dim_customers"] = _load_df_to_table(
            conn, pd.read_csv(raw_dir / "customers.csv"), "dim_customers"
        )
        counts["dim_experiment_assignment"] = _load_df_to_table(
            conn,
            pd.read_csv(raw_dir / "experiment_assignment.csv"),
            "dim_experiment_assignment",
        )

        # 3. Cleaned facts & audit tables (from data/processed/)
        for table, csv_name in [
            ("store_nights", "store_nights.csv"),
            ("delivered_orders", "delivered_orders.csv"),
            ("refunds", "refunds.csv"),
            ("cancelled_orders", "cancelled_orders.csv"),
            ("test_orders_removed", "test_orders_removed.csv"),
            ("duplicate_audit_log", "duplicate_audit_log.csv"),
            ("cleaning_log", "cleaning_log.csv"),
        ]:
            df = pd.read_csv(processed_dir / csv_name, low_memory=False)
            counts[table] = _load_df_to_table(conn, df, table)

        # 4. Enforce foreign key integrity across entire database.
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"SQLite foreign_key_check failed: {fk_violations[:5]}")

        # Record view row count check.
        counts["vw_experiment_itt"] = int(
            conn.execute("SELECT COUNT(*) FROM vw_experiment_itt;").fetchone()[0]
        )

        conn.commit()
    finally:
        conn.close()

    # Atomic replace.
    tmp_db.replace(db_path)
    return counts


if __name__ == "__main__":
    row_counts = build_sqlite_db()
    print(f"Built SQLite database: {DB_PATH}")
    for tbl, cnt in row_counts.items():
        print(f"  {tbl:30s}: {cnt:9,d}")
