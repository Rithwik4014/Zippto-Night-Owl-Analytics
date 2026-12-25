"""Central configuration for Zippto Night Owl Analytics data cleaning."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_DATASET_DIR = PROJECT_ROOT / "1797833337810-zippto_night_owl_v1.1"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
SQL_DIR = PROJECT_ROOT / "sql"
MANIFEST_PATH = RAW_DIR / "manifest.json"
DB_PATH = PROCESSED_DIR / "zippto_night_owl.db"
SCHEMA_SQL_PATH = SQL_DIR / "schema.sql"

DATASET_FILES = [
    "README.md",
    "questions.md",
    "cost_sheet.json",
    "cost_rider_by_hour.csv",
    "stores.csv",
    "riders.csv",
    "customers.csv",
    "experiment_assignment.csv",
    "orders.csv",
]

# Exact canonical city lookup (after strip + lower).
CITY_MAP: Dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "mum": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "ggn": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}

CANONICAL_CITIES = ("Bengaluru", "Gurugram", "Hyderabad", "Mumbai")

# Approved window definitions from questions.md & Phase 2 sign-off.
LAUNCH_TIMESTAMP_IST = "2026-09-28 00:00:00"
NIGHT_HOURS_IST = (0, 1, 2, 3)  # 00:00:00 to 03:59:59 IST
POST_LAUNCH_START_DATE = "2026-09-28"
POST_LAUNCH_END_DATE = "2026-11-22"
EXPECTED_POST_LAUNCH_NIGHTS = 56
EXPECTED_NIGHT_ENABLED_STORES = 16
EXPECTED_STORE_NIGHTS = EXPECTED_POST_LAUNCH_NIGHTS * EXPECTED_NIGHT_ENABLED_STORES  # 896
EXPECTED_TOTAL_ASSIGNED_USERS = 42_000


def load_cost_sheet(raw_dir: Path = RAW_DIR) -> Dict[str, Any]:
    """Load cost parameters dynamically from verified cost_sheet.json."""
    cost_path = raw_dir / "cost_sheet.json"
    with cost_path.open("r", encoding="utf-8") as f:
        return json.load(f)
