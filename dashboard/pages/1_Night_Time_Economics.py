"""Page B: Night-Time Economics (Hourly, City, Cost Structure, Refunds & Break-Even)."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import (  # noqa: E402
    chart_city_profitability,
    chart_cm_waterfall,
    chart_hourly_trends,
    chart_refund_attribution,
    chart_store_breakeven,
)
from dashboard.data_loader import (  # noqa: E402
    cached_city_night_economics,
    cached_hourly,
    cached_static_csv,
    cached_store_nights,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import format_inr, format_inr_compact, inject_custom_css, kpi_card  # noqa: E402


def main() -> None:
    st.set_page_config(page_title="Night-Time Economics · Zippto", page_icon="🌙", layout="wide")
    inject_custom_css()

    st.sidebar.markdown("## 🦉 Zippto Night Owl")
    is_live = render_data_source_badge()
    filters = render_sidebar_filters(
        show_period=True,
        show_hour=True,
        show_experiment=True,
        show_date_range=True,
        show_week=True,
        default_post_launch=True,
    )

    st.title("🌙 Night-Time Economics & Break-Even Analysis")
    st.caption(
        "Unit economics, rider/packaging/fixed-store cost structure, refund impact, and "
        "store-night break-even density (post-launch window: 2026-09-28 to 2026-11-22 IST)."
    )

    try:
        with st.spinner("Computing night-time unit economics..."):
            breakeven_df = cached_static_csv("experiment", "breakeven_matrix.csv")
            ref_cmp_df = cached_static_csv("analysis", "refund_attribution_comparison.csv")
            if is_live:
                hourly_df = cached_hourly(
                    filters["cities"], filters["date_start"], filters["date_end"],
                    filters["periods"], filters["hours"], filters["weeks"], filters["experiment_groups"],
                )
                city_night = cached_city_night_economics(
                    filters["cities"], filters["date_start"], filters["date_end"],
                    filters["hours"], filters["weeks"], filters["experiment_groups"],
                )
                store_df = cached_store_nights(
                    filters["cities"], filters["date_start"], filters["date_end"], filters["weeks"],
                )
            else:
                hourly_df = cached_static_csv("analysis", "breakdown_hourly.csv")
                city_night = cached_static_csv("analysis", "q07_worst_city_night_cm.csv").rename(
                    columns={
                        "total_cm_refund_adj": "cm_refund_adj",
                        "total_cm_pre_refund": "cm_pre_refund",
                        "cm_refund_adj_per_order": "cm_refund_adj_per_order",
                        "cm_pre_refund_excl_store_per_order": "var_cm_refund_adj_per_order",
                    }
                )
                city_night["orders_per_store_night"] = city_night["night_orders"] / city_night["store_nights"]
                store_df = cached_static_csv("analysis", "store_night_performance.csv")
                st.info("Running in Demo Mode from aggregated CSV exports.")
    except Exception as exc:
        st.error(f"Error loading night economics data: {exc}")
        return

    be_ctrl = float(breakeven_df.loc[(breakeven_df["rider_cost_per_order_inr"] == 58.0) & (breakeven_df["delivery_fee_inr"] == 25.0), "breakeven_orders_per_store_night"].iloc[0])
    be_fd = float(breakeven_df.loc[(breakeven_df["rider_cost_per_order_inr"] == 58.0) & (breakeven_df["delivery_fee_inr"] == 0.0), "breakeven_orders_per_store_night"].iloc[0])

    # Top Night KPI Strip
    n_ord = int(city_night["night_orders"].sum()) if not city_night.empty else 0
    n_sn = int(city_night["store_nights"].sum()) if not city_night.empty else 0
    fixed_cost = float(city_night["fixed_store_cost_total"].sum() if "fixed_store_cost_total" in city_night.columns else city_night["fixed_store_cost"].sum()) if not city_night.empty else 0.0
    total_cm = float(city_night["cm_refund_adj"].sum()) if not city_night.empty else 0.0
    density = n_ord / n_sn if n_sn > 0 else 0.0
    if is_live and n_ord > 0:
        rider_po = float(city_night["rider_cost"].sum()) / n_ord
        pkg_po = float(city_night["packaging_cost"].sum()) / n_ord
        store_po = float(city_night["allocated_store_cost"].sum()) / n_ord
        ref_abs = -float(city_night["refund_gmv_negative"].sum())
    else:
        q06_n = cached_static_csv("analysis", "q06_contribution_margin.csv").set_index("period").loc["night"]
        rider_po = float(q06_n["rider_cost_per_order"])
        pkg_po = float(q06_n["packaging_cost_per_order"])
        store_po = float(q06_n["store_cost_per_order"])
        ref_abs = 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown(kpi_card("Night Orders", f"{n_ord:,}", f"{n_sn:,} store-nights"), unsafe_allow_html=True)
    k2.markdown(
        kpi_card("Avg Orders / Store-Night", f"{density:.2f}", f"₹25 fee BE: {be_ctrl:.1f}", tone="pos" if density >= be_ctrl else "neg"),
        unsafe_allow_html=True,
    )
    k3.markdown(
        kpi_card("Night CM / Order", format_inr(total_cm / n_ord if n_ord > 0 else 0, signed=True), f"Total: {format_inr_compact(total_cm, signed=True)}", tone="pos" if total_cm >= 0 else "neg"),
        unsafe_allow_html=True,
    )
    k4.markdown(
        kpi_card("Cost Stack / Order", format_inr(rider_po + pkg_po + store_po), f"Rider ₹{rider_po:.0f} · Pkg ₹{pkg_po:.0f} · Store ₹{store_po:.0f}"),
        unsafe_allow_html=True,
    )
    k5.markdown(
        kpi_card("Fixed Night-Store Cost", format_inr_compact(fixed_cost), "₹2,300 / store-night"),
        unsafe_allow_html=True,
    )

    if len(filters["experiment_groups"]) == 1:
        st.caption(
            f"ℹ️ Showing night orders for `{filters['experiment_groups'][0]}` only. "
            "Fixed store-night cost (`₹2,300/night`) reflects full store overhead and is NOT reduced by arm filter."
        )

    st.markdown("")
    st.plotly_chart(chart_hourly_trends(hourly_df), width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(chart_city_profitability(city_night), width="stretch")
    with col2:
        st.plotly_chart(chart_refund_attribution(ref_cmp_df), width="stretch")

    if is_live and n_ord > 0:
        gm_pre = float(city_night["gross_gmv"].sum() - city_night["total_discount"].sum()) * 0.22
        ref_margin = float(city_night["refund_gmv_negative"].sum()) * 0.22
        st.plotly_chart(
            chart_cm_waterfall(
                goods_margin_pre=gm_pre,
                delivery_fee=float(city_night["delivery_fee"].sum()),
                refund_margin_adj=ref_margin,
                rider_cost=float(city_night["rider_cost"].sum()),
                packaging_cost=float(city_night["packaging_cost"].sum()),
                fixed_store_cost=float(city_night["allocated_store_cost"].sum()),
                title="Filtered Night Owl Contribution Margin Waterfall (₹)",
            ),
            width="stretch",
        )

    st.markdown("### Store-Night Break-Even Analysis")
    st.plotly_chart(chart_store_breakeven(store_df, breakeven_ctrl=be_ctrl, breakeven_fd=be_fd), width="stretch")

    with st.expander("Break-Even Density Matrix (Rider Cost × Night Delivery Fee)"):
        st.dataframe(breakeven_df, width="stretch", hide_index=True)

    with st.expander("City-Level Night Economics Table"):
        st.dataframe(city_night, width="stretch", hide_index=True)

    with st.expander("Store-Level Night Performance Table"):
        st.dataframe(store_df, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
