"""Page B: Night-Time Economics — Structured Financial Deep-Dive."""
from __future__ import annotations

import sys
from pathlib import Path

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
    cached_demo_city_night_economics,
    cached_demo_hourly,
    cached_hourly,
    cached_static_csv,
    cached_store_nights,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import (  # noqa: E402
    format_inr,
    format_inr_compact,
    inject_custom_css,
    insight_card,
    kpi_card,
    page_header,
    section_header,
    sidebar_brand,
)


def main() -> None:
    st.set_page_config(page_title="Night-Time Economics · Zippto", page_icon="🌙", layout="wide")
    inject_custom_css()

    sidebar_brand()
    is_live = render_data_source_badge()
    filters = render_sidebar_filters(
        show_period=True,
        show_hour=True,
        show_experiment=True,
        show_date_range=True,
        show_week=True,
        default_post_launch=True,
    )

    page_header(
        kicker=f"Financial Deep-Dive · {filters['date_start']} to {filters['date_end']} IST",
        title="Night-Time Economics & Break-Even Analysis",
        subtitle=(
            "Hourly demand vs margin curve, city-level unit economics, rider/packaging/store cost stack, "
            "refund attribution impact, and store-night break-even density. All timestamps are in IST."
        ),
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
                hourly_df = cached_demo_hourly()
                city_night = cached_demo_city_night_economics()
                store_df = cached_static_csv("analysis", "store_night_performance.csv")
                st.caption("ℹ️ Running in Aggregated Reports (Demo Mode) — interactive filters require the local SQLite database.")
    except Exception as exc:
        st.error(f"Error loading night economics data: {exc}")
        return

    be_ctrl = float(
        breakeven_df.loc[
            (breakeven_df["rider_cost_per_order_inr"] == 58.0) & (breakeven_df["delivery_fee_inr"] == 25.0),
            "breakeven_orders_per_store_night",
        ].iloc[0]
    )
    be_fd = float(
        breakeven_df.loc[
            (breakeven_df["rider_cost_per_order_inr"] == 58.0) & (breakeven_df["delivery_fee_inr"] == 0.0),
            "breakeven_orders_per_store_night",
        ].iloc[0]
    )

    n_ord = int(city_night["night_orders"].sum()) if not city_night.empty else 0
    n_sn = int(city_night["store_nights"].sum()) if not city_night.empty else 0
    fixed_cost = (
        float(city_night["fixed_store_cost_total"].sum() if "fixed_store_cost_total" in city_night.columns else city_night["fixed_store_cost"].sum())
        if not city_night.empty
        else 0.0
    )
    total_cm = float(city_night["cm_refund_adj"].sum()) if not city_night.empty else 0.0
    density = n_ord / n_sn if n_sn > 0 else 0.0
    if is_live and n_ord > 0:
        rider_po = float(city_night["rider_cost"].sum()) / n_ord
        pkg_po = float(city_night["packaging_cost"].sum()) / n_ord
        store_po = float(city_night["allocated_store_cost"].sum()) / n_ord
    else:
        q06_n = cached_static_csv("analysis", "q06_contribution_margin.csv").set_index("period").loc["night"]
        rider_po = float(q06_n["rider_cost_per_order"])
        pkg_po = float(q06_n["packaging_cost_per_order"])
        store_po = float(q06_n["store_cost_per_order"])

    # KPI Strip (3 + 2 for generous desktop/tablet breathing room)
    k_top = st.columns(3)
    k_top[0].markdown(
        kpi_card("Night Orders", f"{n_ord:,}", f"{n_sn:,} active store-nights", tone="blue"),
        unsafe_allow_html=True,
    )
    k_top[1].markdown(
        kpi_card(
            "Orders / Store-Night",
            f"{density:.2f}",
            f"₹25-fee break-even: {be_ctrl:.1f}",
            tone="pos" if density >= be_ctrl else "neg",
            badge=("ABOVE BE" if density >= be_ctrl else "BELOW BE", "pos" if density >= be_ctrl else "neg"),
        ),
        unsafe_allow_html=True,
    )
    k_top[2].markdown(
        kpi_card(
            "Night CM / Order",
            format_inr(total_cm / n_ord if n_ord > 0 else 0, signed=True),
            f"Total: {format_inr_compact(total_cm, signed=True)}",
            tone="pos" if total_cm >= 0 else "neg",
        ),
        unsafe_allow_html=True,
    )
    k_bot = st.columns(2)
    k_bot[0].markdown(
        kpi_card(
            "Full Cost / Order",
            format_inr(rider_po + pkg_po + store_po),
            f"Rider ₹{rider_po:.0f} · Pkg ₹{pkg_po:.0f} · Store ₹{store_po:.0f}",
            tone="amber",
        ),
        unsafe_allow_html=True,
    )
    k_bot[1].markdown(
        kpi_card(
            "Fixed Store Overhead",
            format_inr_compact(fixed_cost),
            "₹2,300 / night-enabled store",
            tone="neutral",
        ),
        unsafe_allow_html=True,
    )

    if len(filters["experiment_groups"]) == 1:
        st.caption(
            f"ℹ️ Showing night orders for `{filters['experiment_groups'][0]}` only. "
            "Fixed store-night cost (`₹2,300/night`) reflects full store overhead and is NOT reduced by experiment-arm filtering."
        )

    section_header(
        "01 · Temporal Profile",
        "Hourly Order Volume & Contribution Margin",
        "Every night hour (00:00–03:59 IST) operates at negative loaded CM; Zippto is closed from 04:00 to 05:59 IST.",
    )
    st.plotly_chart(chart_hourly_trends(hourly_df), width="stretch")

    section_header(
        "02 · City & Refund Economics",
        "City Profitability vs Refund Attribution",
        "Left: variable vs fully-loaded night CM/order by city. Right: why parent-order refund attribution is essential.",
    )
    st.plotly_chart(chart_city_profitability(city_night), width="stretch")
    st.plotly_chart(chart_refund_attribution(ref_cmp_df), width="stretch")

    section_header(
        "03 · Cost Stack Bridge",
        "Night Owl Revenue & Cost Waterfall",
        "Breaks down how 22% goods margin and delivery fees are consumed by rider payout, packaging, and fixed night-store overhead.",
    )
    if n_ord > 0:
        if is_live:
            gm_pre = float(city_night["gross_gmv"].sum() - city_night["total_discount"].sum()) * 0.22
            ref_margin = float(city_night["refund_gmv_negative"].sum()) * 0.22
            deliv_fee = float(city_night["delivery_fee"].sum())
            r_cost = float(city_night["rider_cost"].sum())
            p_cost = float(city_night["packaging_cost"].sum())
            s_cost = float(city_night["allocated_store_cost"].sum())
        else:
            ue_n = cached_static_csv("analysis", "unit_economics_summary.csv").set_index("period").loc["night"]
            gm_pre = float(ue_n["goods_margin_pre_refund"])
            ref_margin = float(ue_n["goods_margin_refund_adj"] - ue_n["goods_margin_pre_refund"])
            deliv_fee = float(ue_n["delivery_fee_revenue"])
            r_cost = float(ue_n["rider_cost"])
            p_cost = float(ue_n["packaging_cost"])
            s_cost = float(ue_n["fixed_night_store_cost"])
        st.plotly_chart(
            chart_cm_waterfall(
                goods_margin_pre=gm_pre,
                delivery_fee=deliv_fee,
                refund_margin_adj=ref_margin,
                rider_cost=r_cost,
                packaging_cost=p_cost,
                fixed_store_cost=s_cost,
                title=f"Night Owl Contribution Margin Waterfall ({n_ord:,} orders)",
            ),
            width="stretch",
        )
        st.markdown(
            '<div class="chart-note"><strong>Interpretation:</strong> Even with higher night delivery-fee pricing in Control, '
            'the fixed ₹2,300/store-night cost exceeds the combined variable margin left after ₹58 rider payouts and ₹7 packaging.</div>',
            unsafe_allow_html=True,
        )

    section_header(
        "04 · Store-Level Density",
        "Store-Night Break-Even Analysis",
        "Compares each of the 16 night-enabled stores against the ₹25-fee and ₹0-fee break-even density lines.",
    )
    st.plotly_chart(chart_store_breakeven(store_df, breakeven_ctrl=be_ctrl, breakeven_fd=be_fd), width="stretch")

    t1, t2, t3 = st.columns(3)
    t1.markdown(
        insight_card(
            "Takeaway · Density Gap",
            "Hyderabad & Gurugram drag the P&L",
            "Both average ~22–24 orders/store-night — inflating fixed store cost to ₹98–₹102/order vs ₹51 in Bengaluru.",
        ),
        unsafe_allow_html=True,
    )
    t2.markdown(
        insight_card(
            "Takeaway · Rider Cost",
            "₹58 vs ₹34 daytime payout",
            "Night rider payouts are +71% higher than daytime hours (06–21 IST). Cutting night payout to ₹42 trims loss by ₹16/order.",
        ),
        unsafe_allow_html=True,
    )
    t3.markdown(
        insight_card(
            "Takeaway · Refunds",
            "Night refunds run +0.91 pp higher",
            "2.72% of night GMV is refunded (vs 1.81% day). Parent-order attribution prevents ₹1.38 L of timing distortion.",
        ),
        unsafe_allow_html=True,
    )

    with st.expander("Break-Even Density Matrix (Rider Cost × Night Delivery Fee)"):
        st.dataframe(breakeven_df, width="stretch", hide_index=True)

    with st.expander("City-Level Night Economics Table"):
        st.dataframe(city_night, width="stretch", hide_index=True)

    with st.expander("Store-Level Night Performance Table"):
        st.dataframe(store_df, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
