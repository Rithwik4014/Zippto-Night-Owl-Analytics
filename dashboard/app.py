"""Zippto Night Owl Analytics — Page A: Executive Overview (CFO Command Centre)."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import chart_cm_waterfall, chart_night_vs_day_comparison  # noqa: E402
from dashboard.data_loader import (  # noqa: E402
    cached_demo_period_kpis,
    cached_experiment_summary,
    cached_period_kpis,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import (  # noqa: E402
    callout_card,
    format_inr,
    format_inr_compact,
    format_pct,
    inject_custom_css,
    insight_card,
    kpi_card,
    page_header,
    section_header,
    sidebar_brand,
)


def main() -> None:
    st.set_page_config(
        page_title="Zippto Night Owl · Executive Overview",
        page_icon="🦉",
        layout="wide",
        initial_sidebar_state="auto",
    )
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
        kicker=f"CFO Command Centre · {filters['date_start']} to {filters['date_end']} IST",
        title="Zippto Night Owl — Executive Overview",
        subtitle=(
            "Profitability, unit economics, and A/B test verdict for midnight-to-4:00 AM IST grocery delivery "
            "across Bengaluru, Mumbai, Gurugram, and Hyderabad. All timestamps are in IST."
        ),
    )

    try:
        with st.spinner("Loading verified financial & operational metrics..."):
            if is_live:
                if not filters["cities"] or not filters["periods"] or not filters["experiment_groups"]:
                    st.warning("Select at least one city, operating period, and experiment arm in the sidebar.")
                    return
                period_df = cached_period_kpis(
                    filters["cities"], filters["date_start"], filters["date_end"],
                    filters["periods"], filters["hours"], filters["weeks"], filters["experiment_groups"],
                )
            else:
                period_df = cached_demo_period_kpis()
                st.caption(
                    "ℹ️ Aggregated Reports (Demo Mode) · Pre-computed post-launch window: 2026-09-28 to 2026-11-22 IST. "
                    "Dynamic cross-filtering requires the local SQLite database."
                )
            exp_summary = cached_experiment_summary()
    except Exception as exc:
        st.error(f"Failed to load executive metrics: {exc}")
        return

    if period_df.empty or period_df["orders"].sum() == 0:
        st.warning("No delivered orders match the selected filters.")
        return

    # Aggregate core executive metrics cleanly (identical calculations to Phase 2–4)
    total_orders = int(period_df["orders"].sum())
    gross_gmv = float(period_df["gross_gmv"].sum())
    net_gmv = float(period_df["net_gmv"].sum())

    night_row = period_df.loc[period_df["period"] == "night"]
    day_row = period_df.loc[period_df["period"] == "day"]

    night_orders = int(night_row["orders"].iloc[0]) if not night_row.empty else 0
    night_share = 100.0 * night_orders / total_orders
    night_cm_total = float(night_row["cm_refund_adj"].iloc[0]) if night_orders > 0 else 0.0
    night_cm_ord = (night_cm_total / night_orders) if night_orders > 0 else 0.0
    night_gross_gmv = float(night_row["gross_gmv"].iloc[0]) if night_orders > 0 else 0.0
    night_aov = (night_gross_gmv / night_orders) if night_orders > 0 else 0.0
    night_ref_rate = (
        100.0 * (-float(night_row["refund_gmv_negative"].iloc[0])) / night_gross_gmv
        if night_gross_gmv > 0
        else 0.0
    )

    day_orders = int(day_row["orders"].iloc[0]) if not day_row.empty else 0
    day_cm_total = float(day_row["cm_refund_adj"].iloc[0]) if day_orders > 0 else 0.0
    day_cm_ord = (day_cm_total / day_orders) if day_orders > 0 else 0.0
    day_gross_gmv = float(day_row["gross_gmv"].iloc[0]) if day_orders > 0 else 0.0
    day_aov = (day_gross_gmv / day_orders) if day_orders > 0 else 0.0
    day_ref_rate = (
        100.0 * (-float(day_row["refund_gmv_negative"].iloc[0])) / day_gross_gmv
        if day_gross_gmv > 0
        else 0.0
    )

    # Core Executive Narrative (Above the Fold)
    p_itt = exp_summary["primary_itt"]
    cm_var = exp_summary["var_cm_causal_itt"]
    nov = exp_summary["novelty_test"]

    st.markdown(
        callout_card(
            title="Night-time demand is strong, but current unit economics are unprofitable.",
            body=(
                f"Night Owl generates <strong>{format_pct(night_share)}</strong> of delivered volume "
                f"(<strong>{night_orders:,}</strong> orders), yet loses "
                f"<strong>{format_inr(night_cm_ord, signed=True)}/order</strong> "
                f"(<strong>{format_inr_compact(night_cm_total, signed=True)}</strong> net) after fixed ₹2,300/night store costs. "
                f"<strong>Recommendation:</strong> Do <strong>not</strong> roll out unconditional ₹0 free night delivery — "
                f"the overall treatment effect on orders per assigned user was <strong>{p_itt['pct_lift_vs_ctrl']:+.2f}%</strong>, "
                f"but order-volume lift declined over the experiment period and by Week 16 no statistically detectable lift remained "
                f"(−0.03% observed, p = 0.994), while variable CM fell by "
                f"<strong>{format_inr(cm_var['diff_treat_minus_ctrl'], signed=True)}/assigned user</strong>."
            ),
            tone="danger" if night_cm_ord < 0 else "success",
        ),
        unsafe_allow_html=True,
    )
    st.caption(
        "Filter scope: KPI cards, Night vs Day chart, and waterfalls respond to sidebar filters in Live SQLite Mode. "
        "The Free-Delivery experiment findings above reflect the fixed 42,000-user randomized cohort (2026-09-28 to 2026-11-22 IST)."
    )

    # Prominent 6-KPI Command Grid (3 × 2 for crisp desktop breathing room)
    r1 = st.columns(3)
    r1[0].markdown(
        kpi_card(
            label="Total Delivered Orders",
            value=f"{total_orders:,}",
            subtitle=f"Gross GMV {format_inr_compact(gross_gmv)} · Net GMV {format_inr_compact(net_gmv)}",
            tone="blue",
            badge=("16-WK CLEAN" if filters["date_start"] <= "2026-08-03" else "POST-LAUNCH", "blue"),
        ),
        unsafe_allow_html=True,
    )
    r1[1].markdown(
        kpi_card(
            label="Night-Time Orders",
            value=f"{night_orders:,}",
            subtitle=f"{format_pct(night_share)} share of filtered volume · 00:00–03:59 IST",
            tone="blue",
            badge=("DEMAND", "blue"),
        ),
        unsafe_allow_html=True,
    )
    r1[2].markdown(
        kpi_card(
            label="Night-Time Contribution Margin",
            value=format_inr(night_cm_ord, signed=True),
            unit="/ order",
            subtitle=f"Total: {format_inr_compact(night_cm_total, signed=True)} (refund-adjusted, incl. store cost)",
            tone="neg" if night_cm_ord < 0 else "pos",
            badge=("LOSS" if night_cm_ord < 0 else "PROFIT", "neg" if night_cm_ord < 0 else "pos"),
        ),
        unsafe_allow_html=True,
    )

    r2 = st.columns(3)
    r2[0].markdown(
        kpi_card(
            label="Day-Time Contribution Margin",
            value=format_inr(day_cm_ord, signed=True),
            unit="/ order",
            subtitle=f"Total: {format_inr_compact(day_cm_total, signed=True)} across {day_orders:,} day orders",
            tone="pos" if day_cm_ord >= 0 else "neg",
            badge=("CORE PROFIT" if day_cm_ord >= 0 else "LOSS", "pos" if day_cm_ord >= 0 else "neg"),
        ),
        unsafe_allow_html=True,
    )
    r2[1].markdown(
        kpi_card(
            label="Night-Time Refund Rate",
            value=format_pct(night_ref_rate),
            unit="of GMV",
            subtitle=f"vs {format_pct(day_ref_rate)} day ({night_ref_rate - day_ref_rate:+.2f} pp gap · parent-attributed)",
            tone="amber" if night_ref_rate > day_ref_rate else "pos",
        ),
        unsafe_allow_html=True,
    )
    r2[2].markdown(
        kpi_card(
            label="Night-Time AOV",
            value=format_inr(night_aov, decimals=0),
            unit="gross",
            subtitle=f"vs {format_inr(day_aov, decimals=0)} day ({format_inr(night_aov - day_aov, decimals=0, signed=True)} gap)",
            tone="neutral",
        ),
        unsafe_allow_html=True,
    )

    # 3 Strategic Takeaway Cards
    i1, i2, i3 = st.columns(3)
    i1.markdown(
        insight_card(
            "01 · Root Cause of Loss",
            "Fixed store overhead drives the deficit",
            "Every city is variable-CM positive at night (+₹44.85 to +₹47.12/order), but low nightly density spreads ₹2,300/night across too few orders.",
        ),
        unsafe_allow_html=True,
    )
    i2.markdown(
        insight_card(
            "02 · Free-Delivery Verdict",
            "Reject unconditional ₹0 night fee",
            f"Overall ITT lift was {p_itt['pct_lift_vs_ctrl']:+.2f}% (p < 0.001), but order-volume lift declined over time ({nov['late_weeks_15_16_avg_lift_pct']:+.2f}% observed in Wk 15–16; no statistically detectable lift in Wk 16, p = 0.994).",
        ),
        unsafe_allow_html=True,
    )
    i3.markdown(
        insight_card(
            "03 · Path to Profitability",
            "Focus on Top-2 cities & rider cost",
            "Bengaluru + Mumbai at ₹25 fee average 39.7 orders/store-night (+₹16.1K profit over 8 weeks). Lowering rider cost to ₹42 nears network breakeven.",
        ),
        unsafe_allow_html=True,
    )

    section_header(
        "Unit Economics Comparison",
        "Night vs Day Financial & Service Snapshot",
        "Side-by-side comparison of refund-adjusted margin per order, gross basket size, on-time SLA %, and refund rate.",
    )
    st.plotly_chart(chart_night_vs_day_comparison(period_df), width="stretch")

    section_header(
        "Contribution Margin Bridge",
        "How Revenue Turns into Profit (or Loss)",
        "Green bars add revenue/margin; rose-red bars represent refund drag, variable costs, and fixed night-store overhead; blue bar is final Net CM.",
    )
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
                subtitle="Fixed ₹2,300/night store cost turns variable margin negative",
            ),
            width="stretch",
        )
    else:
        st.info("No night orders in current filter selection.")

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
                subtitle="No fixed night-store cost · lower ₹34–₹42 rider payout",
            ),
            width="stretch",
        )
    else:
        st.info("No day orders in current filter selection.")

    st.markdown(
        '<div class="chart-note"><strong>How to read the waterfall:</strong> Start at Goods Margin (22% of GMV minus discounts), '
        'add Delivery Fee revenue, deduct the 22% goods margin lost on parent-attributed refunds, subtract Rider and Packaging costs, '
        'and finally deduct allocated Fixed Night-Store overhead (₹2,300/store-night) to arrive at refund-adjusted Net CM.</div>',
        unsafe_allow_html=True,
    )

    with st.expander("View Underlying Period P&L Summary Table"):
        disp = period_df[[
            "period", "orders", "gross_gmv", "refund_gmv_negative", "net_gmv",
            "delivery_fee", "rider_cost", "packaging_cost", "allocated_store_cost",
            "cm_pre_refund", "cm_refund_adj",
        ]].copy()
        disp["cm_per_order_refund_adj"] = disp["cm_refund_adj"] / disp["orders"]
        st.dataframe(
            disp,
            width="stretch",
            hide_index=True,
            column_config={
                "period": "Period",
                "orders": st.column_config.NumberColumn("Orders", format="%d"),
                "gross_gmv": st.column_config.NumberColumn("Gross GMV", format="₹%.2f"),
                "refund_gmv_negative": st.column_config.NumberColumn("Refunds", format="₹%.2f"),
                "net_gmv": st.column_config.NumberColumn("Net GMV", format="₹%.2f"),
                "delivery_fee": st.column_config.NumberColumn("Delivery Fee", format="₹%.2f"),
                "rider_cost": st.column_config.NumberColumn("Rider Cost", format="₹%.2f"),
                "packaging_cost": st.column_config.NumberColumn("Packaging", format="₹%.2f"),
                "allocated_store_cost": st.column_config.NumberColumn("Fixed Store Cost", format="₹%.2f"),
                "cm_pre_refund": st.column_config.NumberColumn("CM (Pre-Refund)", format="₹%.2f"),
                "cm_refund_adj": st.column_config.NumberColumn("CM (Refund-Adj)", format="₹%.2f"),
                "cm_per_order_refund_adj": st.column_config.NumberColumn("CM / Order", format="₹%.2f"),
            },
        )


if __name__ == "__main__":
    main()
