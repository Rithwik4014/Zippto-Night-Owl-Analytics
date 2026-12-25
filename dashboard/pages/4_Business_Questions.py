"""Page E: All 12 Business Questions — Executive Q&A Explorer."""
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
from dashboard.styles import (  # noqa: E402
    format_inr,
    format_pct,
    inject_custom_css,
    kpi_card,
    page_header,
    section_header,
    sidebar_brand,
)


def main() -> None:
    st.set_page_config(page_title="12 Business Questions · Zippto", page_icon="📋", layout="wide")
    inject_custom_css()

    sidebar_brand()
    render_data_source_badge()

    page_header(
        kicker="Submission Answer Index · SQL + Python Verified",
        title="The 12 Business Questions",
        subtitle=(
            "Complete, auditable answers to <code>questions.md</code>, computed directly from the cleaned SQLite database "
            "and cross-validated against independent Python calculations."
        ),
    )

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

    # Quick-scan highlight strip
    s1, s2, s3, s4 = st.columns(4)
    s1.markdown(
        kpi_card("Q1 · Clean Orders", f"{int(q01.iloc[0]['delivered_orders_all_16w']):,}", "All 16 weeks delivered", tone="blue"),
        unsafe_allow_html=True,
    )
    s2.markdown(
        kpi_card("Q6 · Night CM / Order", format_inr(q06_idx.loc["night", "cm_per_order_refund_adj"], signed=True), "Refund-adjusted, incl. store cost", tone="neg"),
        unsafe_allow_html=True,
    )
    s3.markdown(
        kpi_card("Q7 · Worst Night City", str(q07.iloc[0]["city"]), f"{format_inr(q07.iloc[0]['cm_refund_adj_per_order'], signed=True)} / night order", tone="neg"),
        unsafe_allow_html=True,
    )
    s4.markdown(
        kpi_card("Q12 · Exp. Order Lift", f"{q12_idx.loc['free_delivery', 'pct_lift_fd_vs_ctrl']:+.2f}%", "ITT · 42,000 assigned users", tone="pos"),
        unsafe_allow_html=True,
    )

    section_header("Explorer", "Browse & Search All 12 Answers", "Filter by topic or keyword; expand any item to inspect its supporting table and SQL query.")

    fc1, fc2 = st.columns([2.2, 1.3])
    with fc1:
        search = st.text_input("Search questions", placeholder="Search e.g. refund, city, repeat, UTC, experiment...")
    with fc2:
        topic = st.selectbox(
            "Topic Filter",
            options=["All Topics", "Scale & Demand", "Profitability", "Service & Quality", "Data Quality", "Experiment"],
        )

    items = [
        (1, "Scale & Demand", "Delivered orders after cleaning (all 16 weeks)", f"{int(q01.iloc[0]['delivered_orders_all_16w']):,} orders", "143,255 pre-launch (Wk 1–8) and 173,726 post-launch (Wk 9–16).", q01, "q01_delivered_orders.sql"),
        (2, "Scale & Demand", "Net GMV by city since launch (ranked)", f"1. {q02.iloc[0]['city']} ({format_inr(q02.iloc[0]['net_gmv'])})", f"{q02.iloc[0]['city']} and {q02.iloc[1]['city']} drive {q02.iloc[0]['net_gmv_share_pct'] + q02.iloc[1]['net_gmv_share_pct']:.2f}% of post-launch net GMV.", q02, "q02_net_gmv_by_city.sql"),
        (3, "Scale & Demand", "Share of orders since launch that are night orders (%)", format_pct(q03.iloc[0]["night_share_pct"], 2), f"{int(q03.iloc[0]['night_orders']):,} night orders out of {int(q03.iloc[0]['total_orders_post_launch']):,} post-launch deliveries.", q03, "q03_night_order_share.sql"),
        (4, "Scale & Demand", "AOV (gross GMV) of night vs day orders since launch", f"Night {format_inr(q04_idx.loc['night', 'aov_gross_gmv'])} · Day {format_inr(q04_idx.loc['day', 'aov_gross_gmv'])}", f"Night baskets are {format_inr(q04_idx.loc['night', 'aov_gross_gmv'] - q04_idx.loc['day', 'aov_gross_gmv'], signed=True)} smaller than daytime baskets.", q04, "q04_aov_night_vs_day.sql"),
        (5, "Service & Quality", "On-time % (delivered ≤ promised), night vs day", f"Night {format_pct(q05_idx.loc['night', 'on_time_pct'])} · Day {format_pct(q05_idx.loc['day', 'on_time_pct'])}", "Night benefits from a wider 15-minute promise window vs 10 minutes during the day.", q05, "q05_on_time_pct.sql"),
        (6, "Profitability", "Contribution margin per order, night vs day since launch", f"Night {format_inr(q06_idx.loc['night', 'cm_per_order_refund_adj'], signed=True)} · Day {format_inr(q06_idx.loc['day', 'cm_per_order_refund_adj'], signed=True)}", f"Pre-refund night CM is {format_inr(q06_idx.loc['night', 'cm_per_order_pre_refund'], signed=True)}/order; excluding fixed store overhead it is {format_inr(q06_idx.loc['night', 'cm_per_order_refund_adj_excl_store'], signed=True)}/order.", q06, "q06_contribution_margin.sql"),
        (7, "Profitability", "City with most negative contribution margin per night order", f"{q07.iloc[0]['city']} ({format_inr(q07.iloc[0]['cm_refund_adj_per_order'], signed=True)}/order)", f"Low nightly order density spreads ₹5,15,200 fixed store cost across only {int(q07.iloc[0]['night_orders']):,} orders.", q07, "q07_worst_city_night_cm.sql"),
        (8, "Scale & Demand", "Night repeat rate (2+ night orders since launch)", f"{format_pct(q08.iloc[0]['night_repeat_rate_pct'])}", f"{int(q08.iloc[0]['repeat_customers_2plus']):,} of {int(q08.iloc[0]['unique_night_customers']):,} active night customers placed 2+ orders.", q08, "q08_night_repeat_rate.sql"),
        (9, "Service & Quality", "Refund rate (refunded GMV % of GMV), night vs day", f"Night {format_pct(q09_idx.loc['night', 'refund_rate_gmv_pct'])} · Day {format_pct(q09_idx.loc['day', 'refund_rate_gmv_pct'])}", "Refunds are attributed 1:1 to parent orders via base_order_id (avoiding timing bias).", q09, "q09_refund_rate.sql"),
        (10, "Data Quality", "Duplicate order rows removed", f"{int(q10.iloc[0]['duplicate_rows_removed']):,} rows", f"{int(q10.iloc[0]['exact_duplicates_removed']):,} exact + {int(q10.iloc[0]['format_or_spelling_duplicates_removed']):,} format/spelling-only; 0 business-field conflicts.", q10, "q10_duplicates_removed.sql"),
        (11, "Data Quality", "Raw rows stamped in UTC", f"{int(q11.iloc[0]['raw_rows_stamped_in_utc']):,} rows ({format_pct(q11.iloc[0]['utc_share_pct'])})", "Reconciled across all 5 disjoint SQLite partitions covering 340,249 raw rows.", q11, "q11_utc_raw_rows.sql"),
        (12, "Experiment", "Experiment: night orders/assigned user & % lift (ITT)", f"FD {q12_idx.loc['free_delivery', 'night_orders_per_assigned_user']:.4f} vs Ctrl {q12_idx.loc['control', 'night_orders_per_assigned_user']:.4f} ({q12_idx.loc['free_delivery', 'pct_lift_fd_vs_ctrl']:+.2f}%)", "Uses all 42,000 assigned users including zero-order customers. See Experiment page for p-values and novelty decay.", q12, "q12_experiment_lift.sql"),
    ]

    shown = 0
    for num, cat, question, headline, takeaway, df, sql_file in items:
        if topic != "All Topics" and cat != topic:
            continue
        if search and search.lower() not in f"q{num} {cat} {question} {headline} {takeaway} {sql_file}".lower():
            continue
        shown += 1
        with st.expander(f"Q{num:02d} · [{cat}]  {question}  —  {headline}", expanded=(num in (6, 7, 12) and topic == "All Topics" and not search)):
            st.markdown(f"**Key Takeaway:** {takeaway}")
            st.dataframe(df, width="stretch", hide_index=True)
            st.caption(f"SQL source: `sql/{sql_file}`")
            try:
                st.code(load_sql_text(sql_file), language="sql")
            except FileNotFoundError:
                pass

    if shown == 0:
        st.info("No questions match the current search or topic filter.")


if __name__ == "__main__":
    main()
