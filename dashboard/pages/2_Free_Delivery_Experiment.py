"""Page C: Free Delivery Experiment — Statistical Inference, Novelty & Scenarios."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dashboard.charts import (  # noqa: E402
    chart_city_treatment_effects,
    chart_experiment_arm_comparison,
    chart_fee_lift_heatmap,
    chart_weekly_novelty_trend,
)
from dashboard.data_loader import (  # noqa: E402
    cached_demo_experiment_itt,
    cached_experiment_itt,
    cached_experiment_summary,
    cached_static_csv,
    render_data_source_badge,
    render_sidebar_filters,
)
from dashboard.styles import (  # noqa: E402
    callout_card,
    format_inr,
    inject_custom_css,
    kpi_card,
    page_header,
    pill,
    section_header,
    sidebar_brand,
)


def _fmt_p(p: float) -> str:
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def main() -> None:
    st.set_page_config(page_title="Free Delivery Experiment · Zippto", page_icon="🧪", layout="wide")
    inject_custom_css()

    sidebar_brand()
    is_live = render_data_source_badge()
    filters = render_sidebar_filters(
        show_period=False,
        show_hour=False,
        show_experiment=True,
        show_date_range=False,
        show_week=True,
        default_post_launch=True,
    )

    page_header(
        kicker="Causal A/B Evaluation · Fixed Cohort 2026-09-28 to 2026-11-22 IST (n = 42,000)",
        title="Free Delivery Experiment Evaluation",
        subtitle=(
            "Customer-level randomized test comparing ₹0 night delivery fee (<code>free_delivery</code>, n=21,098) "
            "vs ₹25 fee (<code>control</code>, n=20,902) across post-launch Weeks 9–16 (IST). "
            "Headline statistical tests, CIs, novelty trend, and rollout scenarios always reflect the full fixed randomized cohort; "
            "sidebar filters apply to Section 02 ('Filtered Causal ITT Comparison') in Live SQLite Mode."
        ),
    )

    try:
        with st.spinner("Loading statistical evaluation artifacts..."):
            summary = cached_experiment_summary()
            itt_full_tbl = cached_static_csv("experiment", "itt_user_metrics_comparison.csv")
            order_lvl_tbl = cached_static_csv("experiment", "order_level_cluster_robust.csv")
            weekly_te = cached_static_csv("experiment", "weekly_treatment_effects.csv")
            city_te = cached_static_csv("experiment", "city_treatment_effects.csv")
            sens_df = cached_static_csv("experiment", "fee_lift_sensitivity.csv")
            mov_df = cached_static_csv("experiment", "mov_threshold_analysis.csv")
            scen_df = cached_static_csv("experiment", "rollout_scenarios.csv")
            bal_df = cached_static_csv("experiment", "randomization_balance.csv")
            boot_df = cached_static_csv("experiment", "bootstrap_cis.csv")
            if is_live:
                itt_live = cached_experiment_itt(
                    filters["cities"], filters["weeks"], filters["experiment_groups"]
                )
            else:
                itt_live = cached_demo_experiment_itt()
                st.caption("ℹ️ Running in Aggregated Reports (Demo Mode) — interactive filters require the local SQLite database.")
    except Exception as exc:
        st.error(f"Error loading experiment data: {exc}")
        return

    srm = summary["srm_overall"]
    conv = summary["conversion_test"]
    p_itt = summary["primary_itt"]
    cm_var = summary["var_cm_causal_itt"]
    nov = summary["novelty_test"]
    het = summary["heterogeneity_test"]
    freq = summary["conditional_frequency_test"]

    wk16_row = weekly_te.loc[weekly_te["week_num"] == 16].iloc[0]
    wk16_lift = float(wk16_row["pct_lift_vs_ctrl"])
    wk16_p = float(wk16_row["p_value"])

    # Hero Executive Finding Banner
    st.markdown(
        callout_card(
            title=(
                f"Free delivery increased orders per assigned user by {p_itt['pct_lift_vs_ctrl']:.2f}%, "
                f"but reduced variable contribution margin by {format_inr(abs(cm_var['diff_treat_minus_ctrl']))} per assigned user."
            ),
            body=(
                f"<strong>Causal verdict:</strong> Do <strong>not</strong> launch unconditional ₹0 night delivery. "
                f"Variable CM excludes fixed ₹20.61 L store overhead so higher order volume is never penalized by fixed-cost allocation. "
                f"Order-volume lift declined over the experiment period. By Week 16, no statistically detectable lift remained "
                f"({wk16_lift:+.2f}% observed, p = {wk16_p:.3f}; Weeks 15–16 average observed lift: {nov['late_weeks_15_16_avg_lift_pct']:+.2f}%, "
                f"not claimed as statistically significant; OLS trend: <strong>{nov['slope_pct_lift_per_week']:+.2f}%/wk, p = {nov['slope_pct_lift_p_value']:.4f}</strong>)."
            ),
            tone="danger",
        ),
        unsafe_allow_html=True,
    )

    # Top Headline KPI Cards (3 + 2 for crisp spacing & zero pill clipping)
    e_top = st.columns(3)
    e_top[0].markdown(
        kpi_card(
            "SRM Integrity",
            "PASS" if not srm["srm_detected_p_lt_0_001"] else "ALERT",
            f"χ² = {srm['chi2_stat']:.2f} · p = {srm['p_value']:.3f} · 100% compliance",
            tone="pos" if not srm["srm_detected_p_lt_0_001"] else "neg",
            badge=("RANDOMIZED", "pos"),
        ),
        unsafe_allow_html=True,
    )
    e_top[1].markdown(
        kpi_card(
            "Orders / User Lift",
            f"{p_itt['pct_lift_vs_ctrl']:+.2f}%",
            f"+{p_itt['diff_treat_minus_ctrl']:.4f} · 95% CI [{p_itt['ci_95_low']:+.4f}, {p_itt['ci_95_high']:+.4f}]",
            tone="pos",
            badge=("SIGNIFICANT", "pos"),
        ),
        unsafe_allow_html=True,
    )
    e_top[2].markdown(
        kpi_card(
            "Conversion Rate Lift",
            f"{conv['diff_pp']:+.2f} pp",
            f"95% CI [{conv['diff_ci_95_low_pp']:+.2f}, {conv['diff_ci_95_high_pp']:+.2f}] · p = {conv['p_value']:.3f}",
            tone="neutral",
            badge=("NOT SIG.", "muted"),
        ),
        unsafe_allow_html=True,
    )
    e_bot = st.columns(2)
    e_bot[0].markdown(
        kpi_card(
            "Variable CM / User",
            format_inr(cm_var["diff_treat_minus_ctrl"], signed=True),
            f"95% CI [{format_inr(cm_var['ci_95_low'], signed=True)}, {format_inr(cm_var['ci_95_high'], signed=True)}]",
            tone="neg",
            badge=("SIG. LOSS", "neg"),
        ),
        unsafe_allow_html=True,
    )
    e_bot[1].markdown(
        kpi_card(
            "Novelty Decay",
            f"{nov['slope_pct_lift_per_week']:+.2f}%",
            f"per week · p = {nov['slope_pct_lift_p_value']:.4f} · Wk 16: {wk16_lift:+.2f}% obs. (p = {wk16_p:.3f})",
            tone="neg" if nov["novelty_effect_detected_p_lt_0_05"] else "neutral",
            badge=("NOVELTY", "neg" if nov["novelty_effect_detected_p_lt_0_05"] else "muted"),
        ),
        unsafe_allow_html=True,
    )

    section_header(
        "01 · Statistical Verdict Matrix",
        "Statistically Significant vs Insignificant Findings",
        "Separates causal ITT effects (all 42,000 assigned users) from secondary/conditional checks to prevent misinterpretation.",
    )
    sig_col, ns_col = st.columns(2)
    with sig_col:
        st.markdown(
            f"""
            <div class="kpi-card kpi-card-pos" style="margin-bottom:0.8rem">
                <div class="kpi-top-row"><span class="kpi-label">Statistically Significant (α = 0.05)</span>{pill("ROBUST", "pos")}</div>
                <ul style="margin:0.35rem 0 0 1.1rem;font-size:0.84rem;line-height:1.65;color:#E2E8F0">
                    <li><strong>Night orders / assigned user (ITT):</strong> {p_itt['mean_ctrl']:.4f} → {p_itt['mean_treat']:.4f} (<strong>{p_itt['pct_lift_vs_ctrl']:+.2f}%</strong>, Holm p = {_fmt_p(p_itt['p_value_holm'])})</li>
                    <li><strong>Variable CM / assigned user (Causal):</strong> {format_inr(cm_var['mean_ctrl'])} → {format_inr(cm_var['mean_treat'])} (<strong>{format_inr(cm_var['diff_treat_minus_ctrl'], signed=True)}</strong>, Holm p = {_fmt_p(cm_var['p_value_holm'])})</li>
                    <li><strong>Novelty decay trend (Wk 9–16):</strong> slope <strong>{nov['slope_pct_lift_per_week']:+.2f}%/wk</strong> (p = {nov['slope_pct_lift_p_value']:.4f})</li>
                    <li><strong>Active-user order frequency*:</strong> {freq['mean_ctrl']:.2f} → {freq['mean_treat']:.2f} (<strong>{freq['pct_lift_vs_ctrl']:+.2f}%</strong>, p = {_fmt_p(freq['p_value'])})</li>
                </ul>
                <div class="kpi-sub" style="margin-top:0.45rem">*Conditional on post-randomization ordering; descriptive only, not strictly ITT.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with ns_col:
        day_sp = summary["day_spillover_itt"]
        aov_row = order_lvl_tbl.iloc[0]
        ot_row = order_lvl_tbl.loc[order_lvl_tbl["metric"].str.contains("On-time")].iloc[0]
        ref_row = order_lvl_tbl.loc[order_lvl_tbl["metric"].str.contains("Refunded")].iloc[0]
        st.markdown(
            f"""
            <div class="kpi-card kpi-card-neutral" style="margin-bottom:0.8rem">
                <div class="kpi-top-row"><span class="kpi-label">Not Statistically Significant (α = 0.05)</span>{pill("NULL RESULT", "muted")}</div>
                <ul style="margin:0.35rem 0 0 1.1rem;font-size:0.84rem;line-height:1.65;color:#CBD5E1">
                    <li><strong>Night conversion rate (ITT):</strong> {conv['rate_ctrl_pct']:.2f}% → {conv['rate_treat_pct']:.2f}% ({conv['diff_pp']:+.2f} pp, p = {conv['p_value']:.4f})</li>
                    <li><strong>Daytime spillover / cannibalization:</strong> {day_sp['diff_treat_minus_ctrl']:+.4f} day orders/user (p = {day_sp['p_value']:.4f})</li>
                    <li><strong>Gross AOV (cluster-robust):</strong> {aov_row['diff_treat_minus_ctrl']:+.2f} ₹/order (p = {aov_row['p_value']:.4f})</li>
                    <li><strong>On-time SLA / Refund rate:</strong> {ot_row['diff_treat_minus_ctrl']*100:+.2f} pp (p = {ot_row['p_value']:.4f}) · {ref_row['diff_treat_minus_ctrl']*100:+.2f} pp (p = {ref_row['p_value']:.4f})</li>
                    <li><strong>City heterogeneity (treat × city):</strong> F = {het['interaction_f_stat']:.2f}, p = {het['interaction_p_value']:.4f}</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    section_header(
        "02 · Filtered Causal ITT Comparison",
        "Treatment vs Control Across Assigned Users",
        "Zero-order users are strictly retained inside every city/week denominator. Fixed store overhead is excluded.",
    )
    if not itt_live.empty:
        st.plotly_chart(chart_experiment_arm_comparison(itt_live), width="stretch")
        itt_cols = [
            "experiment_group", "assigned_users", "unique_ordering_customers", "total_night_orders",
            "conversion_rate_pct", "orders_per_assigned_user", "var_cm_adj_per_assigned_user",
        ]
        st.dataframe(itt_live[[c for c in itt_cols if c in itt_live.columns]], width="stretch", hide_index=True)

    section_header(
        "03 · Persistence Check",
        "Weekly Treatment Effects & Novelty Decay",
        "Tracks Week 9 (launch) through Week 16 with 95% confidence band and linear OLS decay slope.",
    )
    st.plotly_chart(chart_weekly_novelty_trend(weekly_te, slope_pct=nov["slope_pct_lift_per_week"]), width="stretch")

    section_header(
        "04 · Heterogeneity & Pricing Economics",
        "City-Level Effects & Fee × Order-Lift Sensitivity",
        "At ₹58 night rider cost, ₹0 delivery requires +73.3% sustained lift just to break even vs the ₹25 fee.",
    )
    st.plotly_chart(chart_city_treatment_effects(city_te), width="stretch")
    st.plotly_chart(chart_fee_lift_heatmap(sens_df), width="stretch")

    section_header(
        "05 · Strategic Decision Table",
        "8-Week Network Rollout Scenarios (42,000 Users)",
        "Compares Control, Free Delivery, actual 50/50 mix, Top-2 Cities rationalization, and lower rider cost.",
    )
    st.dataframe(
        scen_df,
        width="stretch",
        hide_index=True,
        column_config={
            "scenario": "Scenario",
            "orders_8w": st.column_config.NumberColumn("Orders (8W)", format="%d"),
            "avg_orders_per_store_night": st.column_config.NumberColumn("Orders / Store-Night", format="%.2f"),
            "var_cm_per_order_inr": st.column_config.NumberColumn("Var CM / Order", format="₹%.2f"),
            "total_var_cm_8w_inr": st.column_config.NumberColumn("Total Var CM", format="₹%.0f"),
            "fixed_store_cost_8w_inr": st.column_config.NumberColumn("Fixed Store Cost", format="₹%.0f"),
            "net_cm_after_store_8w_inr": st.column_config.NumberColumn("Net CM After Store", format="₹%.0f"),
        },
    )

    with st.expander("Conditional Order-Level Metrics (Ordering Customers ONLY — Selection Caveat, NOT ITT)"):
        st.caption(
            "These metrics condition on post-randomization ordering behavior and must NOT be interpreted "
            "as causal ITT treatment effects."
        )
        st.dataframe(order_lvl_tbl, width="stretch", hide_index=True)

    with st.expander("Full ITT Statistical Table (Welch t, 95% CIs, Holm-Bonferroni & Bootstrap CIs)"):
        st.dataframe(itt_full_tbl, width="stretch", hide_index=True)
        st.dataframe(boot_df, width="stretch", hide_index=True)

    with st.expander("Randomization Balance Check (Pre-Launch Weeks 1–8 Covariates)"):
        st.dataframe(bal_df, width="stretch", hide_index=True)

    with st.expander("Minimum Order Value (MOV) Threshold Analysis (Static Volume Upper Bound)"):
        st.dataframe(mov_df, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
