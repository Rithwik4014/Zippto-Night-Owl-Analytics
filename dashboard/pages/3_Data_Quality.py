"""Page D: Data Quality, Cleaning Reconciliation & Audit Summary."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import chart_data_reconciliation_funnel, chart_refund_attribution  # noqa: E402
from dashboard.data_loader import (  # noqa: E402
    cached_cleaning_audit,
    cached_static_csv,
    render_data_source_badge,
)
from dashboard.styles import inject_custom_css, kpi_card  # noqa: E402


def main() -> None:
    st.set_page_config(page_title="Data Quality · Zippto", page_icon="🛡️", layout="wide")
    inject_custom_css()

    st.sidebar.markdown("## 🦉 Zippto Night Owl")
    render_data_source_badge()

    st.title("🛡️ Data Quality & Cleaning Reconciliation")
    st.caption(
        "Complete read-only audit of raw → cleaned row conservation, duplicate handling, UTC→IST conversion, "
        "city normalization, test order exclusion, and parent-order refund attribution."
    )

    try:
        with st.spinner("Loading cleaning audit summary..."):
            audit = cached_cleaning_audit()
            q01 = cached_static_csv("analysis", "q01_delivered_orders.csv").iloc[0]
            q10 = cached_static_csv("analysis", "q10_duplicates_removed.csv").iloc[0]
            q11 = cached_static_csv("analysis", "q11_utc_raw_rows.csv").iloc[0]
            ref_cmp = cached_static_csv("analysis", "refund_attribution_comparison.csv")
    except Exception as exc:
        st.error(f"Error loading data quality audit: {exc}")
        return

    raw_rows = int(q11["total_raw_rows_reconciled"])
    delivered = int(q01["delivered_orders_all_16w"])
    dups = int(q10["duplicate_rows_removed"])
    utc_rows = int(q11["raw_rows_stamped_in_utc"])
    test_rm = int(audit.get("test_unique_orders_removed", 900))
    cancelled = int(audit.get("cancelled_unique_orders", 8661))
    refunds = int(audit.get("refunds_unique_rows", 10005))

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown(kpi_card("Raw Order Rows", f"{raw_rows:,}", "Source untouched (SHA-256)"), unsafe_allow_html=True)
    k2.markdown(kpi_card("Clean Delivered", f"{delivered:,}", "All 16 weeks, non-test", tone="pos"), unsafe_allow_html=True)
    k3.markdown(kpi_card("Duplicates Removed", f"{dups:,}", f"{int(q10['exact_duplicates_removed']):,} exact · {int(q10['format_or_spelling_duplicates_removed']):,} format"), unsafe_allow_html=True)
    k4.markdown(kpi_card("UTC Rows Converted", f"{utc_rows:,}", f"{q11['utc_share_pct']:.2f}% of raw rows"), unsafe_allow_html=True)
    k5.markdown(kpi_card("Test Orders Excluded", f"{test_rm:,}", "C_TEST_QA · gmv = ₹1.00"), unsafe_allow_html=True)

    st.markdown("")
    st.plotly_chart(
        chart_data_reconciliation_funnel(raw_rows, dups, test_rm, cancelled, refunds, delivered),
        width="stretch",
    )

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown("### Duplicate Audit Breakdown")
        dup_tbl = pd.DataFrame([
            {"Category": "Exact row duplicates (15 cols identical)", "Removed Rows": int(q10["exact_duplicates_removed"])},
            {"Category": "Format / spelling only (same IST & business fields)", "Removed Rows": int(q10["format_or_spelling_duplicates_removed"])},
            {"Category": "Business field conflicts", "Removed Rows": int(q10["business_conflict_duplicates_removed"])},
            {"Category": "Total duplicate rows removed", "Removed Rows": int(q10["duplicate_rows_removed"])},
            {"Category": "— of which non-test", "Removed Rows": int(q10["non_test_duplicates_removed"])},
            {"Category": "— of which test/QA", "Removed Rows": int(q10["test_duplicates_removed"])},
        ])
        st.dataframe(dup_tbl, width="stretch", hide_index=True)

        if "raw_city_counts" in audit:
            st.markdown("### Raw City Spellings Normalized (13 → 4)")
            city_tbl = pd.DataFrame(
                [{"Raw Value": repr(k), "Row Count": v} for k, v in sorted(audit["raw_city_counts"].items(), key=lambda x: -x[1])]
            )
            st.dataframe(city_tbl, width="stretch", hide_index=True)

    with col_r:
        st.markdown("### Refund Attribution Audit")
        st.plotly_chart(chart_refund_attribution(ref_cmp), width="stretch")
        st.dataframe(ref_cmp, width="stretch", hide_index=True)
        st.caption(
            "Attributing refunds by raw refund event timestamp instead of `base_order_id` placement timestamp "
            "overstates post-launch night refunds because daytime orders are often refunded hours later at night."
        )

    if "cleaning_log" in audit:
        with st.expander("Step-by-Step Cleaning Reconciliation Log"):
            st.dataframe(pd.DataFrame(audit["cleaning_log"]), width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
