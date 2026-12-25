"""Zippto Night Owl Analytics — Page A: Executive Overview."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import chart_cm_waterfall, chart_night_vs_day_comparison  # noqa: E402
from dashboard.data_loader import (  # noqa: E402
    cached_experiment_summary,
    cached_period_kpis,
    cached_static_csv,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import (  # noqa: E402
    format_inr,
    format_inr_compact,
    format_pct,
    inject_custom_css,
    kpi_card,
)


def main() -> None:
    st.set_page_config(
        page_title="Zippto Night Owl Analytics",
        page_icon="🦉",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()

    st.sidebar.markdown("## 🦉 Zippto Night Owl")
    st.sidebar.caption("India AI Open · Round 2 · CFO Profitability & Experiment Dashboard")
    is_live = render_data_source_badge()

    filters = render_sidebar_filters(
        show_period=True,
        show_hour=True,
        show_experiment=True,
        show_date_range=True,
        show_week=True,
        default_post_launch=True,
    )

    st.title("🦉 Zippto Night Owl Analytics — Executive Overview")
    st.caption(
        "Evaluating whether Zippto's midnight-to-4:00 AM IST grocery delivery operations are profitable "
        "and whether unconditional free delivery should be rolled out."
    )

    try:
        with st.spinner("Loading verified financial & operational metrics..."):
            if is_live:
                if not filters["cities"] or not filters["periods"] or not filters["experiment_groups"]:
                    st.warning("Select at least one city, period, and experiment group in the sidebar.")
                    return
                period_df = cached_period_kpis(
                    filters["cities"], filters["date_start"], filters["date_end"],
                    filters["periods"], filters["hours"], filters["weeks"], filters["experiment_groups"],
                )
            else:
                q06 = cached_static_csv("analysis", "q06_contribution_margin.csv")
                q05 = cached_static_csv("analysis", "q05_on_time_pct.csv")
                ue = cached_static_csv("analysis", "unit_economics_summary.csv")
                ue_p = ue.loc[ue["period"].isin(["night", "day"])].copy()
                period_df = ue_p.merge(
                    q05[["period", "on_time_orders"]], on="period", how="left"
                ).rename(columns={"fixed_night_store_cost": "allocated_store_cost"})
                if "night" in period_df["period"].values:
                    period_df.loc[period_df["period"] == "night", "cm_refund_adj_excl_store"] = (
                        period_df.loc[period_df["period"] == "night", "cm_refund_adj"]
                        + period_df.loc[period_df["period"] == "night", "allocated_store_cost"]
                    )
                st.info("Running in Demo Mode from aggregated report CSVs. Filters require the local SQLite database.")

            exp_summary = cached_experiment_summary()
    except Exception as exc:
        st.error(f"Failed to load executive metrics: {exc}")
        return

    if period_df.empty or period_df["orders"].sum() == 0:
        st.warning("No delivered orders match the selected filters.")
        return

    total_orders = int(period_df["orders"].sum())
    gross_gmv = float(period_df["gross_gmv"].sum())
    net_gmv = float(period_df["net_gmv"].sum())
    aov_gross = gross_gmv / total_orders
    total_cm = float(period_df["cm_refund_adj"].sum())
    cm_per_order = total_cm / total_orders

    night_row = period_df.loc[period_df["period"] == "night"]
    day_row = period_df.loc[period_df["period"] == "day"]
    night_orders = int(night_row["orders"].iloc[0]) if not night_row.empty else 0
    night_share = 100.0 * night_orders / total_orders
    night_cm_ord = (float(night_row["cm_refund_adj"].iloc[0]) / night_orders) if night_orders > 0 else 0.0
    day_orders = int(day_row["orders"].iloc[0]) if not day_row.empty else 0
    day_cm_ord = (float(day_row["cm_refund_adj"].iloc[0]) / day_orders) if day_orders > 0 else 0.0

    # Top KPI Strip
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(
        kpi_card("Delivered Orders", f"{total_orders:,}", f"{night_orders:,} night · {day_orders:,} day"),
        unsafe_allow_html=True,
    )
    c2.markdown(
        kpi_card("Gross GMV", format_inr_compact(gross_gmv), f"Net GMV: {format_inr_compact(net_gmv)}"),
        unsafe_allow_html=True,
    )
    c3.markdown(
        kpi_card("Avg Order Value", format_inr(aov_gross), f"Net AOV: {format_inr(net_gmv / total_orders)}"),
        unsafe_allow_html=True,
    )
    c4.markdown(
        kpi_card("Night Order Share", format_pct(night_share), "00:00–03:59 IST window"),
        unsafe_allow_html=True,
    )
    c5.markdown(
        kpi_card(
            "CM / Order (Refund-Adj)",
            format_inr(cm_per_order, signed=True),
            f"Total: {format_inr_compact(total_cm, signed=True)}",
            tone="pos" if cm_per_order >= 0 else "neg",
        ),
        unsafe_allow_html=True,
    )

    st.markdown("")

    # Executive Verdict & Key Business Recommendation
    p_itt = exp_summary["primary_itt"]
    cm_var = exp_summary["var_cm_causal_itt"]
    nov = exp_summary["novelty_test"]

    st.markdown(
        f"""
        <div class="exec-banner">
            <strong>Executive Verdict & Recommendation:</strong>
            At current network scale, Night Owl is <strong>unprofitable</strong>
            ({format_inr(night_cm_ord, signed=True)}/night order vs {format_inr(day_cm_ord, signed=True)}/day order, refund-adjusted).
            <strong>Do NOT roll out unconditional ₹0 free night delivery:</strong> although it lifted
            8-week orders/user by <strong>{p_itt['pct_lift_vs_ctrl']:+.2f}%</strong>, the lift decayed to
            <strong>{nov['late_weeks_15_16_avg_lift_pct']:+.2f}%</strong> in Weeks 15–16 (novelty trend p = {nov['slope_pct_lift_p_value']:.4f}),
            while waiving the ₹25 fee reduced variable CM by <strong>{format_inr(cm_var['diff_treat_minus_ctrl'], signed=True)}/assigned user</strong>
            (p = {cm_var['p_value']:.2e}). Instead, focus on charging ₹25 (or testing a conditional MOV / ₹15 fee),
            rationalizing low-density stores (Hyderabad & Gurugram), and cutting night rider cost toward ₹42–₹48.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Night vs Day Charts
    st.plotly_chart(chart_night_vs_day_comparison(period_df), width="stretch")

    # Side-by-side Waterfalls (Night vs Day)
    col_l, col_r = st.columns(2)
    with col_l:
        if not night_row.empty:
            nr = night_row.iloc[0]
            ref_m = float(nr["goods_margin_refund_adj"] - nr["goods_margin_pre_refund"])
            st.plotly_chart(
                chart_cm_waterfall(
                    goods_margin_pre=float(nr["goods_margin_pre_refund"]),
                    delivery_fee=float(nr["delivery_fee"]),
                    refund_margin_adj=ref_m,
                    rider_cost=float(nr["rider_cost"]),
                    packaging_cost=float(nr["packaging_cost"]),
                    fixed_store_cost=float(nr["allocated_store_cost"]),
                    title=f"Night Owl CM Waterfall ({night_orders:,} orders)",
                ),
                width="stretch",
            )
        else:
            st.info("No night orders in current filter selection.")

    with col_r:
        if not day_row.empty:
            dr = day_row.iloc[0]
            ref_m = float(dr["goods_margin_refund_adj"] - dr["goods_margin_pre_refund"])
            st.plotly_chart(
                chart_cm_waterfall(
                    goods_margin_pre=float(dr["goods_margin_pre_refund"]),
                    delivery_fee=float(dr["delivery_fee"]),
                    refund_margin_adj=ref_m,
                    rider_cost=float(dr["rider_cost"]),
                    packaging_cost=float(dr["packaging_cost"]),
                    fixed_store_cost=float(dr["allocated_store_cost"]),
                    title=f"Daytime CM Waterfall ({day_orders:,} orders)",
                ),
                width="stretch",
            )
        else:
            st.info("No day orders in current filter selection.")

    # Compact Financial Table
    with st.expander("View Underlying Period Summary Table"):
        disp = period_df[[
            "period", "orders", "gross_gmv", "refund_gmv_negative", "net_gmv",
            "delivery_fee", "rider_cost", "packaging_cost", "allocated_store_cost",
            "cm_pre_refund", "cm_refund_adj",
        ]].copy()
        disp["cm_per_order_refund_adj"] = disp["cm_refund_adj"] / disp["orders"]
        st.dataframe(disp, width="stretch", hide_index=True)

    st.caption(
        "Use the left sidebar to explore **Night-Time Economics**, **Free Delivery Experiment**, "
        "**Data Quality**, and all **12 Business Questions**. No customer-level PII is displayed."
    )


if __name__ == "__main__":
    main()
