"""Page E: All 12 Business Questions (Verified Answers, Supporting Tables & SQL)."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.data_loader import (  # noqa: E402
    cached_static_csv,
    load_sql_text,
    render_data_source_badge,
)
from dashboard.styles import format_inr, format_pct, inject_custom_css  # noqa: E402


def main() -> None:
    st.set_page_config(page_title="12 Business Questions · Zippto", page_icon="📋", layout="wide")
    inject_custom_css()

    st.sidebar.markdown("## 🦉 Zippto Night Owl")
    render_data_source_badge()

    st.title("📋 The 12 Business Questions (`questions.md`)")
    st.caption(
        "Every answer is computed directly from the cleaned read-only SQLite database using standalone "
        "SQL queries under `sql/`, cross-validated against independent Python calculations."
    )

    search = st.text_input("Filter questions by keyword", placeholder="e.g., refund, city, repeat, UTC, experiment...")

    try:
        q01 = cached_static_csv("analysis", "q01_delivered_orders.csv")
        q02 = cached_static_csv("analysis", "q02_net_gmv_by_city.csv")
        q03 = cached_static_csv("analysis", "q03_night_order_share.csv")
        q04 = cached_static_csv("analysis", "q04_aov_night_vs_day.csv")
        q05 = cached_static_csv("analysis", "q05_on_time_pct.csv")
        q06 = cached_static_csv("analysis", "q06_contribution_margin.csv")
        q07 = cached_static_csv("analysis", "q07_worst_city_night_cm.csv")
        q08 = cached_static_csv("analysis", "q08_night_repeat_rate.csv")
        q09 = cached_static_csv("analysis", "q09_refund_rate.csv")
        q10 = cached_static_csv("analysis", "q10_duplicates_removed.csv")
        q11 = cached_static_csv("analysis", "q11_utc_raw_rows.csv")
        q12 = cached_static_csv("analysis", "q12_experiment_lift.csv")
    except Exception as exc:
        st.error(f"Error loading business question outputs: {exc}")
        return

    q06_idx = q06.set_index("period")
    q04_idx = q04.set_index("period")
    q05_idx = q05.set_index("period")
    q09_idx = q09.set_index("period")
    q12_idx = q12.set_index("experiment_group")

    items = [
        (1, "Delivered orders after cleaning (all 16 weeks)", f"{int(q01.iloc[0]['delivered_orders_all_16w']):,} orders", q01, "q01_delivered_orders.sql"),
        (2, "Net GMV by city since launch (ranked)", f"1. {q02.iloc[0]['city']} ({format_inr(q02.iloc[0]['net_gmv'])})", q02, "q02_net_gmv_by_city.sql"),
        (3, "Share of orders since launch that are night orders (%)", format_pct(q03.iloc[0]["night_share_pct"], 2), q03, "q03_night_order_share.sql"),
        (4, "AOV (gross GMV) of night vs day orders since launch", f"Night {format_inr(q04_idx.loc['night', 'aov_gross_gmv'])} · Day {format_inr(q04_idx.loc['day', 'aov_gross_gmv'])}", q04, "q04_aov_night_vs_day.sql"),
        (5, "On-time % (delivered ≤ promised), night vs day", f"Night {format_pct(q05_idx.loc['night', 'on_time_pct'])} · Day {format_pct(q05_idx.loc['day', 'on_time_pct'])}", q05, "q05_on_time_pct.sql"),
        (6, "Contribution margin per order, night vs day since launch", f"Night {format_inr(q06_idx.loc['night', 'cm_per_order_refund_adj'], signed=True)} · Day {format_inr(q06_idx.loc['day', 'cm_per_order_refund_adj'], signed=True)} (refund-adj)", q06, "q06_contribution_margin.sql"),
        (7, "City with most negative contribution margin per night order", f"{q07.iloc[0]['city']} ({format_inr(q07.iloc[0]['cm_refund_adj_per_order'], signed=True)}/order)", q07, "q07_worst_city_night_cm.sql"),
        (8, "Night repeat rate (2+ night orders since launch)", f"{format_pct(q08.iloc[0]['night_repeat_rate_pct'])} ({int(q08.iloc[0]['repeat_customers_2plus']):,} / {int(q08.iloc[0]['unique_night_customers']):,})", q08, "q08_night_repeat_rate.sql"),
        (9, "Refund rate (refunded GMV % of GMV), night vs day", f"Night {format_pct(q09_idx.loc['night', 'refund_rate_gmv_pct'])} · Day {format_pct(q09_idx.loc['day', 'refund_rate_gmv_pct'])}", q09, "q09_refund_rate.sql"),
        (10, "Duplicate order rows removed", f"{int(q10.iloc[0]['duplicate_rows_removed']):,} rows ({int(q10.iloc[0]['exact_duplicates_removed']):,} exact + {int(q10.iloc[0]['format_or_spelling_duplicates_removed']):,} format/spelling)", q10, "q10_duplicates_removed.sql"),
        (11, "Raw rows stamped in UTC", f"{int(q11.iloc[0]['raw_rows_stamped_in_utc']):,} rows ({format_pct(q11.iloc[0]['utc_share_pct'])})", q11, "q11_utc_raw_rows.sql"),
        (12, "Experiment: night orders/assigned user & % lift (ITT)", f"FD {q12_idx.loc['free_delivery', 'night_orders_per_assigned_user']:.4f} vs Ctrl {q12_idx.loc['control', 'night_orders_per_assigned_user']:.4f} ({q12_idx.loc['free_delivery', 'pct_lift_fd_vs_ctrl']:+.2f}%)", q12, "q12_experiment_lift.sql"),
    ]

    for num, question, headline, df, sql_file in items:
        if search and search.lower() not in f"q{num} {question} {headline} {sql_file}".lower():
            continue
        with st.expander(f"**Q{num}. {question}** — {headline}", expanded=(num in (6, 7, 12))):
            st.dataframe(df, width="stretch", hide_index=True)
            try:
                st.code(load_sql_text(sql_file), language="sql")
            except FileNotFoundError:
                st.caption(f"SQL source: `sql/{sql_file}`")


if __name__ == "__main__":
    main()
