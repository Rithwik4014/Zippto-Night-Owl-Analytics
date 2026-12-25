"""SQLite read-only query helpers for Phase 3 analysis."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.cleaning.config import DB_PATH, PROJECT_ROOT, SQL_DIR

ANALYSIS_REPORTS_DIR = PROJECT_ROOT / "reports" / "analysis"


def get_readonly_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open SQLite database in read-only URI mode to prevent accidental mutation."""
    if not db_path.exists():
        raise FileNotFoundError(f"SQLite database not found: {db_path}")
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.execute("PRAGMA query_only = ON;")
    return conn


def run_sql_file(conn: sqlite3.Connection, sql_filename: str, sql_dir: Path = SQL_DIR) -> pd.DataFrame:
    """Load a standalone .sql file from sql/ and return results as a DataFrame."""
    sql_path = sql_dir / sql_filename
    if not sql_path.exists():
        raise FileNotFoundError(f"SQL file not found: {sql_path}")
    query = sql_path.read_text(encoding="utf-8")
    return pd.read_sql_query(query, conn)
