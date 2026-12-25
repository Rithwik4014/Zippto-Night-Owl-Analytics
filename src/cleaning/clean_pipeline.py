"""Modular, auditable data cleaning pipeline for Zippto Night Owl Analytics.

Reads strictly from verified copies in data/raw/ (never modifies originals),
normalizes city names and converts UTC timestamps to IST before canonical
order_id deduplication, logs every duplicate and test record, attributes
refunds to parent orders via base_order_id while preserving refund event
timestamps, allocates the 896 post-launch night store-nights (₹20,60,800),
and computes both pre-refund and refund-adjusted contribution margins.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import pandas as pd

from src.cleaning.config import (
    CITY_MAP,
    EXPECTED_NIGHT_ENABLED_STORES,
    EXPECTED_POST_LAUNCH_NIGHTS,
    EXPECTED_STORE_NIGHTS,
    LAUNCH_TIMESTAMP_IST,
    NIGHT_HOURS_IST,
    POST_LAUNCH_END_DATE,
    POST_LAUNCH_START_DATE,
    PROCESSED_DIR,
    RAW_DIR,
    REPORTS_DIR,
    load_cost_sheet,
)
from src.cleaning.copy_raw import verify_raw_manifest


RAW_COMPARE_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_raw",
    "created_at_raw",
    "source_system",
    "status",
    "gmv_str",
    "discount_str",
    "delivery_fee_str",
    "promo_code",
    "promised_minutes_str",
    "delivered_minutes_str",
    "is_test_str",
]

BUSINESS_COMPARE_COLS = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at_ist_str",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
]

SELECTION_RULE_DESC = (
    "Prefer source_system=='app' (native IST), then canonical city_raw==city, "
    "then lowest raw_row_num"
)


def _normalize_city_series(series: pd.Series) -> pd.Series:
    mapped = series.str.strip().str.lower().map(CITY_MAP)
    unmapped_mask = mapped.isna()
    if unmapped_mask.any():
        bad = sorted(series.loc[unmapped_mask].unique().tolist())
        raise ValueError(f"Unmapped raw city values encountered: {bad}")
    return mapped


def _parse_timestamps_to_ist(
    created_at_raw: pd.Series, source_system: pd.Series
) -> tuple[pd.Series, pd.Series, int]:
    ends_with_z = created_at_raw.str.endswith("Z")
    is_legacy = source_system == "legacy_pos"
    mismatch_count = int((ends_with_z != is_legacy).sum())
    was_utc = (ends_with_z | is_legacy).astype(int)

    ist = pd.Series(pd.NaT, index=created_at_raw.index, dtype="datetime64[ns]")
    utc_mask = was_utc == 1
    app_mask = ~utc_mask

    if utc_mask.any():
        ts_utc = pd.to_datetime(created_at_raw.loc[utc_mask], utc=True, errors="raise")
        ist.loc[utc_mask] = ts_utc.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    if app_mask.any():
        ts_app = pd.to_datetime(
            created_at_raw.loc[app_mask], format="%Y-%m-%d %H:%M:%S", errors="raise"
        )
        ist.loc[app_mask] = ts_app

    if ist.isna().any():
        raise ValueError("Timestamp parsing produced NaT values.")
    return ist, was_utc, mismatch_count


def _deduplicate_with_audit(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """Retain one canonical record per order_id and log EVERY row in duplicate groups."""
    df = df.copy()
    df["_pref_app"] = (df["source_system"] != "app").astype(int)
    df["_pref_city"] = (df["city_raw"] != df["city"]).astype(int)

    dup_mask = df.duplicated(subset=["order_id"], keep=False)
    dup_df = df.loc[dup_mask].copy()

    # Classify each duplicate order_id group explicitly.
    group_meta: Dict[str, tuple[str, str]] = {}
    conflict_order_ids: List[str] = []

    for oid, grp in dup_df.groupby("order_id", sort=False):
        raw_diffs = [
            c for c in RAW_COMPARE_COLS if grp[c].astype(str).nunique(dropna=False) > 1
        ]
        biz_diffs = [
            c for c in BUSINESS_COMPARE_COLS if grp[c].nunique(dropna=False) > 1
        ]
        if not raw_diffs:
            dup_type = "exact_duplicate"
        elif not biz_diffs:
            dup_type = "format_or_spelling_only"
        else:
            dup_type = "business_field_conflict"
            conflict_order_ids.append(oid)
        group_meta[oid] = (dup_type, ",".join(raw_diffs))

    # Deterministic canonical selection across entire DataFrame.
    sorted_df = df.sort_values(
        by=["order_id", "_pref_app", "_pref_city", "raw_row_num"],
        ascending=[True, True, True, True],
        kind="mergesort",
    )
    is_retained_flag = (~sorted_df.duplicated(subset=["order_id"], keep="first")).astype(int)
    sorted_df["_is_retained"] = is_retained_flag

    # Build full audit log for all rows belonging to any duplicated order_id.
    audit_src = sorted_df.loc[sorted_df["order_id"].isin(group_meta)].copy()
    audit_src["is_retained"] = audit_src["_is_retained"]
    audit_src["dup_type"] = audit_src["order_id"].map(lambda k: group_meta[k][0])
    audit_src["diff_columns"] = audit_src["order_id"].map(lambda k: group_meta[k][1])
    audit_src["selection_rule"] = SELECTION_RULE_DESC

    audit_cols = [
        "raw_row_num",
        "order_id",
        "is_retained",
        "dup_type",
        "diff_columns",
        "selection_rule",
        "city_raw",
        "city",
        "created_at_raw",
        "created_at_ist_str",
        "source_system",
        "was_utc",
        "status",
        "is_test",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
    ]
    audit_log = audit_src[audit_cols].rename(
        columns={"created_at_ist_str": "created_at_ist"}
    )
    audit_log = audit_log.sort_values(["order_id", "is_retained", "raw_row_num"], ascending=[True, False, True])

    deduped = (
        sorted_df.loc[sorted_df["_is_retained"] == 1]
        .drop(columns=["_pref_app", "_pref_city", "_is_retained"])
        .sort_values("raw_row_num")
        .reset_index(drop=True)
    )

    discarded = audit_log.loc[audit_log["is_retained"] == 0]
    summary = {
        "duplicate_order_ids": len(group_meta),
        "total_rows_in_duplicate_groups": int(len(audit_log)),
        "duplicate_rows_removed": int(len(discarded)),
        "by_dup_type_groups": {
            k: int(v)
            for k, v in pd.Series([m[0] for m in group_meta.values()]).value_counts().to_dict().items()
        } if group_meta else {},
        "by_status_removed": {
            str(k): int(v) for k, v in discarded["status"].value_counts().to_dict().items()
        },
        "by_is_test_removed": {
            str(k): int(v) for k, v in discarded["is_test"].value_counts().to_dict().items()
        },
        "by_source_system_removed": {
            str(k): int(v) for k, v in discarded["source_system"].value_counts().to_dict().items()
        },
        "business_field_conflict_order_ids": conflict_order_ids,
    }
    return deduped, audit_log, summary


def run_cleaning_pipeline(
    raw_dir: Path = RAW_DIR,
    processed_dir: Path = PROCESSED_DIR,
    reports_dir: Path = REPORTS_DIR,
) -> Dict[str, Any]:
    """Execute the full Phase 2 cleaning pipeline from verified raw copies."""
    verify_raw_manifest(raw_dir / "manifest.json")
    processed_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cleaning_log: List[Dict[str, Any]] = []

    def log_step(name: str, before: int | None, after: int | None, notes: str) -> None:
        delta = None if (before is None or after is None) else (after - before)
        cleaning_log.append(
            {
                "step_order": len(cleaning_log) + 1,
                "step_name": name,
                "rows_before": before,
                "rows_after": after,
                "rows_delta": delta,
                "notes": notes,
            }
        )

    # 1. Load raw data (strict string read for orders to preserve exact raw values).
    cost_sheet = load_cost_sheet(raw_dir)
    margin_rate = float(cost_sheet["gross_margin_on_goods"])
    packaging_cost = float(cost_sheet["packaging_cost_per_order"])
    night_store_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    rider_costs = pd.read_csv(raw_dir / "cost_rider_by_hour.csv")
    stores = pd.read_csv(raw_dir / "stores.csv")
    stores["night_enabled"] = stores["night_enabled"].astype(bool).astype(int)
    riders = pd.read_csv(raw_dir / "riders.csv")
    customers = pd.read_csv(raw_dir / "customers.csv")
    exp = pd.read_csv(raw_dir / "experiment_assignment.csv")

    raw_orders = pd.read_csv(raw_dir / "orders.csv", dtype=str, keep_default_na=False)
    n_raw = len(raw_orders)
    log_step(
        "load_raw_orders",
        n_raw,
        n_raw,
        "Loaded verified copy from data/raw/orders.csv (SHA-256 verified against manifest.json).",
    )

    # Preserve raw strings for exact audit comparison.
    df = pd.DataFrame(
        {
            "raw_row_num": np.arange(1, n_raw + 1, dtype=int),
            "order_id": raw_orders["order_id"],
            "customer_id": raw_orders["customer_id"],
            "store_id": raw_orders["store_id"],
            "rider_id": raw_orders["rider_id"],
            "city_raw": raw_orders["city"],
            "created_at_raw": raw_orders["created_at"],
            "source_system": raw_orders["source_system"],
            "status": raw_orders["status"],
            "gmv_str": raw_orders["gmv"],
            "discount_str": raw_orders["discount"],
            "delivery_fee_str": raw_orders["delivery_fee"],
            "promo_code": raw_orders["promo_code"].replace("", np.nan),
            "promised_minutes_str": raw_orders["promised_minutes"],
            "delivered_minutes_str": raw_orders["delivered_minutes"],
            "is_test_str": raw_orders["is_test"],
        }
    )
    df["gmv"] = df["gmv_str"].astype(float)
    df["discount"] = df["discount_str"].astype(float)
    df["delivery_fee"] = df["delivery_fee_str"].astype(float)
    df["promised_minutes"] = df["promised_minutes_str"].astype(int)
    df["delivered_minutes"] = pd.to_numeric(df["delivered_minutes_str"], errors="coerce")
    if not set(df["is_test_str"].unique()).issubset({"True", "False"}):
        raise ValueError(f"Unexpected is_test values: {df['is_test_str'].unique()}")
    df["is_test"] = (df["is_test_str"] == "True").astype(int)

    # 2. Normalize city names before deduplication.
    raw_city_counts = {str(k): int(v) for k, v in df["city_raw"].value_counts().to_dict().items()}
    df["city"] = _normalize_city_series(df["city_raw"])
    norm_city_counts = {str(k): int(v) for k, v in df["city"].value_counts().to_dict().items()}
    n_city_changed = int((df["city_raw"] != df["city"]).sum())
    log_step(
        "normalize_city_names",
        n_raw,
        n_raw,
        f"Mapped {len(raw_city_counts)} raw spellings to {len(norm_city_counts)} canonical cities; {n_city_changed:,} rows standardized.",
    )

    # 3. Convert timestamps to IST before deduplication.
    created_ist, was_utc, ss_z_mismatch = _parse_timestamps_to_ist(
        df["created_at_raw"], df["source_system"]
    )
    df["created_at_ist_dt"] = created_ist
    df["created_at_ist_str"] = created_ist.dt.strftime("%Y-%m-%d %H:%M:%S")
    df["ist_date"] = created_ist.dt.strftime("%Y-%m-%d")
    df["ist_hour"] = created_ist.dt.hour.astype(int)
    df["was_utc"] = was_utc
    utc_raw_count = int(was_utc.sum())

    # Boundary timestamp check (exact 00:00:00 and 04:00:00 IST)
    exact_midnight = int((created_ist.dt.strftime("%H:%M:%S") == "00:00:00").sum())
    exact_4am = int((created_ist.dt.strftime("%H:%M:%S") == "04:00:00").sum())
    log_step(
        "convert_timestamps_to_ist",
        n_raw,
        n_raw,
        f"Converted {utc_raw_count:,} UTC rows (legacy_pos/'Z') to IST; 0 parse errors; source_system vs 'Z' mismatches={ss_z_mismatch}; exact 00:00:00={exact_midnight}, exact 04:00:00={exact_4am}.",
    )

    # 4. Canonical deduplication by order_id (with full duplicate audit log).
    deduped, dup_audit_log, dup_summary = _deduplicate_with_audit(df)
    log_step(
        "deduplicate_by_order_id",
        n_raw,
        len(deduped),
        (
            f"Retained 1 canonical row per order_id; logged all {dup_summary['total_rows_in_duplicate_groups']:,} rows "
            f"across {dup_summary['duplicate_order_ids']:,} duplicate groups "
            f"(removed {dup_summary['duplicate_rows_removed']:,}: {dup_summary['by_dup_type_groups']}; "
            f"business_field_conflicts={len(dup_summary['business_field_conflict_order_ids'])})."
        ),
    )

    # 5. Remove test/QA orders (saved to audit CSV).
    test_mask = deduped["is_test"] == 1
    test_raw_rows = int((df["is_test"] == 1).sum())
    test_removed = deduped.loc[test_mask, [
        "raw_row_num", "order_id", "customer_id", "store_id", "rider_id",
        "city_raw", "city", "created_at_raw", "created_at_ist_str", "source_system",
        "was_utc", "status", "gmv", "discount", "delivery_fee", "promo_code",
        "promised_minutes", "delivered_minutes", "is_test",
    ]].rename(columns={"created_at_ist_str": "created_at_ist"}).reset_index(drop=True)

    active_orders = deduped.loc[~test_mask].copy().reset_index(drop=True)
    log_step(
        "remove_test_orders",
        len(deduped),
        len(active_orders),
        f"Removed {len(test_removed):,} unique test/QA orders ({test_raw_rows:,} raw rows incl. {test_raw_rows - len(test_removed)} test duplicates); exported to test_orders_removed.csv.",
    )

    # 6. Split by status into DELIVERED, REFUNDED, CANCELLED.
    valid_statuses = {"DELIVERED", "REFUNDED", "CANCELLED"}
    actual_statuses = set(active_orders["status"].unique())
    if not actual_statuses.issubset(valid_statuses):
        raise ValueError(f"Unexpected order statuses: {actual_statuses - valid_statuses}")

    delivered_raw = active_orders.loc[active_orders["status"] == "DELIVERED"].copy()
    refunds_raw = active_orders.loc[active_orders["status"] == "REFUNDED"].copy()
    cancelled_raw = active_orders.loc[active_orders["status"] == "CANCELLED"].copy()

    log_step(
        "split_cancelled_orders",
        len(active_orders),
        len(delivered_raw) + len(refunds_raw),
        f"Separated {len(cancelled_raw):,} CANCELLED orders into cancelled_orders.csv.",
    )
    log_step(
        "split_refund_rows",
        len(delivered_raw) + len(refunds_raw),
        len(delivered_raw),
        f"Separated {len(refunds_raw):,} REFUNDED adjustment rows into refunds.csv (attributed to parent delivered orders via base_order_id).",
    )

    # Prepare cancelled_orders output.
    launch_dt = pd.Timestamp(LAUNCH_TIMESTAMP_IST)
    cancelled_out = cancelled_raw.assign(
        is_night=cancelled_raw["ist_hour"].isin(NIGHT_HOURS_IST).astype(int),
        is_post_launch=(cancelled_raw["created_at_ist_dt"] >= launch_dt).astype(int),
    )[[
        "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_raw", "created_at_ist_str", "source_system", "was_utc",
        "ist_date", "ist_hour", "is_night", "is_post_launch",
        "gmv", "discount", "delivery_fee", "promo_code", "promised_minutes",
    ]].rename(columns={"created_at_ist_str": "created_at_ist"}).reset_index(drop=True)

    # 7. Enrich delivered orders base flags + store night_enabled + rider cost.
    delivered = delivered_raw.copy()
    delivered["is_night"] = delivered["ist_hour"].isin(NIGHT_HOURS_IST).astype(int)
    delivered["period"] = np.where(delivered["is_night"] == 1, "night", "day")
    delivered["is_post_launch"] = (delivered["created_at_ist_dt"] >= launch_dt).astype(int)

    delivered = delivered.merge(
        stores[["store_id", "night_enabled"]].rename(columns={"night_enabled": "store_night_enabled"}),
        on="store_id",
        how="left",
    )
    if delivered["store_night_enabled"].isna().any():
        raise ValueError("Missing store_id match in stores.csv for delivered_orders.")
    delivered["store_night_enabled"] = delivered["store_night_enabled"].astype(int)

    delivered = delivered.merge(
        rider_costs.rename(columns={"hour": "ist_hour", "rider_cost_per_order": "rider_cost"}),
        on="ist_hour",
        how="left",
    )
    if delivered["rider_cost"].isna().any():
        raise ValueError("Missing rider cost match for ist_hour.")

    delivered["packaging_cost"] = packaging_cost
    delivered["is_on_time"] = (delivered["delivered_minutes"] <= delivered["promised_minutes"]).astype(int)

    # 8. Build & validate refunds linked to parent delivered order via base_order_id.
    if not refunds_raw["order_id"].str.endswith("-R").all():
        raise ValueError("Found REFUNDED row without '-R' suffix.")
    refunds = refunds_raw.copy()
    refunds["base_order_id"] = refunds["order_id"].str.slice(0, -2)
    if refunds["base_order_id"].duplicated().any():
        raise ValueError("Multiple refund rows found for the same base_order_id.")

    parent_lookup = delivered[[
        "order_id", "created_at_ist_dt", "created_at_ist_str", "ist_date", "ist_hour",
        "is_night", "is_post_launch", "gmv", "store_id", "city",
    ]].rename(columns={
        "order_id": "base_order_id",
        "created_at_ist_dt": "parent_order_at_dt",
        "created_at_ist_str": "parent_order_at_ist",
        "ist_date": "parent_order_date",
        "ist_hour": "parent_order_hour",
        "is_night": "parent_is_night",
        "is_post_launch": "parent_is_post_launch",
        "gmv": "parent_gmv",
        "store_id": "parent_store_id",
        "city": "parent_city",
    })
    refunds = refunds.merge(parent_lookup, on="base_order_id", how="left")
    if refunds["parent_order_at_ist"].isna().any():
        raise ValueError("Found orphan refund row with no matching DELIVERED parent order.")
    if (refunds["created_at_ist_dt"] < refunds["parent_order_at_dt"]).any():
        raise ValueError("Found refund event timestamp earlier than parent order timestamp.")
    if (refunds["gmv"] >= 0).any():
        raise ValueError("Found REFUNDED row with non-negative gmv.")

    refunds["refund_gmv"] = refunds["gmv"]
    refunds["refund_abs_gmv"] = -refunds["gmv"]
    refund_ratio = refunds["refund_abs_gmv"] / refunds["parent_gmv"]
    if (refund_ratio > 1.001).any():
        raise ValueError("Found over-refund exceeding parent order GMV.")
    refunds["is_full_refund"] = (refund_ratio >= 0.999).astype(int)

    refunds_out = refunds[[
        "order_id", "base_order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_raw", "created_at_ist_str", "ist_date", "ist_hour", "source_system", "was_utc",
        "refund_gmv", "refund_abs_gmv",
        "parent_order_at_ist", "parent_order_date", "parent_order_hour",
        "parent_is_night", "parent_is_post_launch", "parent_gmv", "is_full_refund",
    ]].rename(columns={
        "order_id": "refund_order_id",
        "created_at_raw": "refund_event_at_raw",
        "created_at_ist_str": "refund_event_at_ist",
        "ist_date": "refund_event_date",
        "ist_hour": "refund_event_hour",
        "source_system": "refund_source_system",
        "was_utc": "refund_was_utc",
    }).reset_index(drop=True)

    # Left-join refunds (1:1) back onto delivered orders (zero double-counting).
    delivered = delivered.merge(
        refunds_out[["base_order_id", "refund_gmv", "refund_event_at_ist"]].rename(
            columns={"base_order_id": "order_id"}
        ),
        on="order_id",
        how="left",
    )
    delivered["has_refund"] = delivered["refund_gmv"].notna().astype(int)
    delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
    delivered["net_gmv"] = delivered["gmv"] + delivered["refund_gmv"]

    # 9. Build store_nights grid (16 night-enabled stores × 56 post-launch nights = 896).
    night_stores = stores.loc[stores["night_enabled"] == 1, ["store_id", "city"]].copy()
    night_dates = pd.date_range(POST_LAUNCH_START_DATE, POST_LAUNCH_END_DATE, freq="D").strftime("%Y-%m-%d")
    if len(night_stores) != EXPECTED_NIGHT_ENABLED_STORES:
        raise ValueError(f"Expected {EXPECTED_NIGHT_ENABLED_STORES} night-enabled stores, got {len(night_stores)}.")
    if len(night_dates) != EXPECTED_POST_LAUNCH_NIGHTS:
        raise ValueError(f"Expected {EXPECTED_POST_LAUNCH_NIGHTS} post-launch nights, got {len(night_dates)}.")

    grid = night_stores.assign(_k=1).merge(
        pd.DataFrame({"night_date": night_dates, "_k": 1}), on="_k"
    ).drop(columns=["_k"])
    assert len(grid) == EXPECTED_STORE_NIGHTS

    night_deliv = delivered.loc[
        (delivered["is_post_launch"] == 1)
        & (delivered["is_night"] == 1)
        & (delivered["ist_date"] >= POST_LAUNCH_START_DATE)
        & (delivered["ist_date"] <= POST_LAUNCH_END_DATE)
    ]
    sn_counts = (
        night_deliv.groupby(["store_id", "ist_date"], as_index=False)["order_id"]
        .count()
        .rename(columns={"ist_date": "night_date", "order_id": "delivered_night_orders"})
    )
    store_nights = grid.merge(sn_counts, on=["store_id", "night_date"], how="left")
    store_nights["delivered_night_orders"] = store_nights["delivered_night_orders"].fillna(0).astype(int)
    store_nights["fixed_store_cost"] = night_store_cost
    store_nights["cost_per_order"] = np.where(
        store_nights["delivered_night_orders"] > 0,
        store_nights["fixed_store_cost"] / store_nights["delivered_night_orders"],
        np.nan,
    )
    store_nights = store_nights.sort_values(["night_date", "store_id"]).reset_index(drop=True)

    # Check that no post-launch delivered night order fell outside the 896 store-nights grid.
    total_grid_orders = int(store_nights["delivered_night_orders"].sum())
    all_post_night_orders = int(((delivered["is_post_launch"] == 1) & (delivered["is_night"] == 1)).sum())
    if total_grid_orders != all_post_night_orders:
        raise ValueError(
            f"Store-night grid captured {total_grid_orders} orders vs {all_post_night_orders} post-launch night orders."
        )

    # Allocate night store cost per delivered night order.
    alloc_lookup = store_nights[["store_id", "night_date", "cost_per_order"]].rename(
        columns={"night_date": "ist_date", "cost_per_order": "_alloc_cost"}
    )
    delivered = delivered.merge(alloc_lookup, on=["store_id", "ist_date"], how="left")
    delivered["store_night_cost_allocated"] = np.where(
        (delivered["is_post_launch"] == 1) & (delivered["is_night"] == 1),
        delivered["_alloc_cost"].fillna(0.0),
        0.0,
    )
    delivered = delivered.drop(columns=["_alloc_cost"])

    # 10. Compute pre-refund and refund-adjusted contribution margins (cost_sheet.json definitions).
    # Pre-refund: Net revenue = margin_rate * (GMV - discount) + delivery_fee
    delivered["gross_margin_pre_refund"] = margin_rate * (delivered["gmv"] - delivered["discount"])
    delivered["net_revenue_pre_refund"] = delivered["gross_margin_pre_refund"] + delivered["delivery_fee"]
    delivered["cm_pre_refund_excl_store"] = (
        delivered["net_revenue_pre_refund"] - delivered["rider_cost"] - delivered["packaging_cost"]
    )
    delivered["cm_pre_refund"] = (
        delivered["cm_pre_refund_excl_store"] - delivered["store_night_cost_allocated"]
    )

    # Refund-adjusted: Net revenue = margin_rate * (net_gmv - discount) + delivery_fee
    # where net_gmv = gmv + refund_gmv (refund_gmv <= 0), avoiding double-counting.
    delivered["gross_margin_refund_adj"] = margin_rate * (delivered["net_gmv"] - delivered["discount"])
    delivered["net_revenue_refund_adj"] = delivered["gross_margin_refund_adj"] + delivered["delivery_fee"]
    delivered["cm_refund_adj_excl_store"] = (
        delivered["net_revenue_refund_adj"] - delivered["rider_cost"] - delivered["packaging_cost"]
    )
    delivered["cm_refund_adj"] = (
        delivered["cm_refund_adj_excl_store"] - delivered["store_night_cost_allocated"]
    )

    delivered_out = delivered[[
        "order_id", "customer_id", "store_id", "rider_id", "city", "city_raw",
        "created_at_raw", "created_at_ist_str", "source_system", "was_utc",
        "ist_date", "ist_hour", "is_night", "period", "is_post_launch", "store_night_enabled",
        "status", "gmv", "discount", "delivery_fee", "promo_code",
        "promised_minutes", "delivered_minutes", "is_on_time",
        "has_refund", "refund_gmv", "refund_event_at_ist", "net_gmv",
        "rider_cost", "packaging_cost", "store_night_cost_allocated",
        "gross_margin_pre_refund", "net_revenue_pre_refund", "cm_pre_refund_excl_store", "cm_pre_refund",
        "gross_margin_refund_adj", "net_revenue_refund_adj", "cm_refund_adj_excl_store", "cm_refund_adj",
    ]].rename(columns={"created_at_ist_str": "created_at_ist"}).reset_index(drop=True)

    log_step(
        "enrich_and_reconcile_delivered",
        len(delivered_out),
        len(delivered_out),
        (
            f"Joined refunds ({int(delivered_out['has_refund'].sum()):,} orders), rider costs, packaging cost (₹{packaging_cost:.2f}), "
            f"and fixed night-store cost (₹{store_nights['fixed_store_cost'].sum():,.2f} across {len(store_nights)} store-nights; "
            f"allocated sum=₹{delivered_out['store_night_cost_allocated'].sum():,.2f})."
        ),
    )

    # Check row conservation invariant.
    conserved = (
        len(delivered_out)
        + len(refunds_out)
        + len(cancelled_out)
        + len(test_removed)
        + dup_summary["duplicate_rows_removed"]
    )
    if conserved != n_raw:
        raise RuntimeError(f"Row conservation failed: {conserved} != {n_raw}")

    # Persist all processed CSV outputs.
    delivered_out.to_csv(processed_dir / "delivered_orders.csv", index=False)
    refunds_out.to_csv(processed_dir / "refunds.csv", index=False)
    cancelled_out.to_csv(processed_dir / "cancelled_orders.csv", index=False)
    test_removed.to_csv(processed_dir / "test_orders_removed.csv", index=False)
    dup_audit_log.to_csv(processed_dir / "duplicate_audit_log.csv", index=False)
    store_nights.to_csv(processed_dir / "store_nights.csv", index=False)
    pd.DataFrame(cleaning_log).to_csv(processed_dir / "cleaning_log.csv", index=False)

    # Persist JSON summary.
    audit_summary: Dict[str, Any] = {
        "raw_orders_rows": n_raw,
        "unique_order_ids_all": int(len(deduped)),
        "duplicate_summary": dup_summary,
        "raw_city_counts": raw_city_counts,
        "canonical_city_counts": norm_city_counts,
        "utc_raw_rows": utc_raw_count,
        "source_system_vs_z_mismatch": ss_z_mismatch,
        "exact_midnight_timestamps": exact_midnight,
        "exact_4am_timestamps": exact_4am,
        "test_raw_rows": test_raw_rows,
        "test_unique_orders_removed": int(len(test_removed)),
        "cancelled_unique_orders": int(len(cancelled_out)),
        "refunds_unique_rows": int(len(refunds_out)),
        "refunds_parent_is_post_launch_night": int(((refunds_out["parent_is_post_launch"] == 1) & (refunds_out["parent_is_night"] == 1)).sum()),
        "refunds_parent_is_post_launch_day": int(((refunds_out["parent_is_post_launch"] == 1) & (refunds_out["parent_is_night"] == 0)).sum()),
        "refunds_parent_is_pre_launch": int((refunds_out["parent_is_post_launch"] == 0).sum()),
        "delivered_unique_orders_all_16w": int(len(delivered_out)),
        "delivered_post_launch_night": int(((delivered_out["is_post_launch"] == 1) & (delivered_out["is_night"] == 1)).sum()),
        "delivered_post_launch_day": int(((delivered_out["is_post_launch"] == 1) & (delivered_out["is_night"] == 0)).sum()),
        "delivered_pre_launch_day": int(((delivered_out["is_post_launch"] == 0) & (delivered_out["is_night"] == 0)).sum()),
        "delivered_pre_launch_night": int(((delivered_out["is_post_launch"] == 0) & (delivered_out["is_night"] == 1)).sum()),
        "date_range_delivered_ist": {
            "min": str(delivered_out["created_at_ist"].min()),
            "max": str(delivered_out["created_at_ist"].max()),
        },
        "store_nights_summary": {
            "post_launch_window": f"{POST_LAUNCH_START_DATE} to {POST_LAUNCH_END_DATE}",
            "night_enabled_stores": int(len(night_stores)),
            "post_launch_nights": int(len(night_dates)),
            "total_store_nights": int(len(store_nights)),
            "active_store_nights": int((store_nights["delivered_night_orders"] > 0).sum()),
            "zero_order_store_nights": int((store_nights["delivered_night_orders"] == 0).sum()),
            "fixed_store_cost_total_inr": float(store_nights["fixed_store_cost"].sum()),
            "allocated_store_cost_sum_inr": float(delivered_out["store_night_cost_allocated"].sum()),
        },
        "cost_sheet": cost_sheet,
        "refund_sum_refunds_table": float(refunds_out["refund_gmv"].sum()),
        "refund_sum_delivered_table": float(delivered_out["refund_gmv"].sum()),
        "cm_diff_pre_minus_refund_adj": float((delivered_out["cm_pre_refund"] - delivered_out["cm_refund_adj"]).sum()),
        "expected_margin_on_abs_refunds": float(-margin_rate * refunds_out["refund_gmv"].sum()),
        "row_conservation_check": {
            "delivered_plus_refunds_plus_cancelled_plus_test_plus_dups": conserved,
            "matches_raw": conserved == n_raw,
        },
        "cleaning_log": cleaning_log,
    }
    (processed_dir / "cleaning_audit_summary.json").write_text(
        json.dumps(audit_summary, indent=2), encoding="utf-8"
    )
    _write_audit_markdown(audit_summary, reports_dir / "cleaning_audit.md")
    return audit_summary


def _write_audit_markdown(summary: Dict[str, Any], path: Path) -> None:
    lines = [
        "# Zippto Night Owl Analytics — Phase 2 Cleaning Audit Log",
        "",
        "## 1. Row-Count Conservation & Pipeline Steps",
        "",
        "| Step | Operation | Rows Before | Rows After | Delta | Notes |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for s in summary["cleaning_log"]:
        rb = f"{s['rows_before']:,}" if s["rows_before"] is not None else "—"
        ra = f"{s['rows_after']:,}" if s["rows_after"] is not None else "—"
        dl = f"{s['rows_delta']:+,}" if s["rows_delta"] is not None else "—"
        lines.append(f"| {s['step_order']} | `{s['step_name']}` | {rb} | {ra} | {dl} | {s['notes']} |")

    dup = summary["duplicate_summary"]
    sn = summary["store_nights_summary"]
    lines.extend([
        "",
        "### Row Conservation Check",
        f"- `delivered ({summary['delivered_unique_orders_all_16w']:,})` + `refunds ({summary['refunds_unique_rows']:,})` + `cancelled ({summary['cancelled_unique_orders']:,})` + `test_removed ({summary['test_unique_orders_removed']:,})` + `duplicates_removed ({dup['duplicate_rows_removed']:,})` = **`{summary['row_conservation_check']['delivered_plus_refunds_plus_cancelled_plus_test_plus_dups']:,}`** (raw = `{summary['raw_orders_rows']:,}`, match = `{summary['row_conservation_check']['matches_raw']}`)",
        "",
        "## 2. Duplicate Audit Breakdown",
        f"- **Duplicated `order_id` groups:** `{dup['duplicate_order_ids']:,}` (all rows logged in `data/processed/duplicate_audit_log.csv`: `{dup['total_rows_in_duplicate_groups']:,}` rows)",
        f"- **Duplicate rows removed:** `{dup['duplicate_rows_removed']:,}`",
        f"- **Group types:** `{dup['by_dup_type_groups']}`",
        f"- **Removed by `status`:** `{dup['by_status_removed']}`",
        f"- **Removed by `is_test`:** `{dup['by_is_test_removed']}`",
        f"- **Removed by `source_system`:** `{dup['by_source_system_removed']}`",
        f"- **Business field conflicts:** `{len(dup['business_field_conflict_order_ids'])}`",
        f"- **Canonical selection rule:** {SELECTION_RULE_DESC}",
        "",
        "## 3. Timestamp & City Normalization",
        f"- **Raw rows stamped in UTC (`legacy_pos` / `'Z'`):** `{summary['utc_raw_rows']:,}` (`source_system` vs `'Z'` mismatch: `{summary['source_system_vs_z_mismatch']}`)",
        f"- **Boundary checks:** exact `00:00:00 IST` = `{summary['exact_midnight_timestamps']}`, exact `04:00:00 IST` = `{summary['exact_4am_timestamps']}`",
        f"- **Delivered IST date range:** `{summary['date_range_delivered_ist']['min']}` to `{summary['date_range_delivered_ist']['max']}`",
        f"- **Canonical cities:** `{summary['canonical_city_counts']}`",
        "",
        "## 4. Delivered Orders Breakdown & Refund Attribution",
        f"- **All 16 weeks delivered (non-test, deduplicated):** `{summary['delivered_unique_orders_all_16w']:,}`",
        f"  - Pre-launch day: `{summary['delivered_pre_launch_day']:,}` | Pre-launch night: `{summary['delivered_pre_launch_night']:,}`",
        f"  - Post-launch day: `{summary['delivered_post_launch_day']:,}` | Post-launch night: `{summary['delivered_post_launch_night']:,}`",
        f"- **Unique refunds linked via `base_order_id`:** `{summary['refunds_unique_rows']:,}`",
        f"  - Parent pre-launch: `{summary['refunds_parent_is_pre_launch']:,}` | Parent post-launch day: `{summary['refunds_parent_is_post_launch_day']:,}` | Parent post-launch night: `{summary['refunds_parent_is_post_launch_night']:,}`",
        f"- **Refund sum check:** `refunds.refund_gmv` = `₹{summary['refund_sum_refunds_table']:,.2f}` vs `delivered_orders.refund_gmv` = `₹{summary['refund_sum_delivered_table']:,.2f}`",
        f"- **Margin delta check (`cm_pre_refund − cm_refund_adj`):** `₹{summary['cm_diff_pre_minus_refund_adj']:,.2f}` vs `0.22 × |refunds|` = `₹{summary['expected_margin_on_abs_refunds']:,.2f}`",
        "",
        "## 5. Fixed Night-Store Cost Reconciliation",
        f"- **Window:** `{sn['post_launch_window']}` ({sn['post_launch_nights']} nights × {sn['night_enabled_stores']} night-enabled stores = `{sn['total_store_nights']}` store-nights)",
        f"- **Active store-nights:** `{sn['active_store_nights']}` | **Zero-order store-nights:** `{sn['zero_order_store_nights']}`",
        f"- **Total fixed night-store cost:** `₹{sn['fixed_store_cost_total_inr']:,.2f}`",
        f"- **Sum of allocated cost on `delivered_orders`:** `₹{sn['allocated_store_cost_sum_inr']:,.2f}`",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    summary = run_cleaning_pipeline()
    print(json.dumps({
        "raw_orders_rows": summary["raw_orders_rows"],
        "delivered_unique_orders_all_16w": summary["delivered_unique_orders_all_16w"],
        "duplicate_rows_removed": summary["duplicate_summary"]["duplicate_rows_removed"],
        "utc_raw_rows": summary["utc_raw_rows"],
        "test_unique_orders_removed": summary["test_unique_orders_removed"],
        "cancelled_unique_orders": summary["cancelled_unique_orders"],
        "refunds_unique_rows": summary["refunds_unique_rows"],
        "row_conservation_ok": summary["row_conservation_check"]["matches_raw"],
    }, indent=2))
