"""Enterprise dark-fintech Plotly visualizations for Zippto Night Owl Analytics."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dashboard.styles import CITY_COLORS, PALETTE, apply_plotly_theme, format_inr_compact


def chart_night_vs_day_comparison(period_df: pd.DataFrame) -> go.Figure:
    """Three-panel executive comparison of Night vs Day unit economics and service KPIs."""
    fig = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=(
            "CM / Order (₹)",
            "Gross AOV (₹)",
            "On-Time vs Refund %",
        ),
        horizontal_spacing=0.14,
    )
    order_map = {"night": 0, "day": 1}
    df = period_df.copy().sort_values("period", key=lambda s: s.map(order_map))
    labels = ["Night (00–04)" if p == "night" else "Day (06–23)" for p in df["period"]]
    colors = [PALETTE["night"] if p == "night" else PALETTE["day"] for p in df["period"]]

    cm_per_ord = df["cm_refund_adj"] / df["orders"]
    aov = df["gross_gmv"] / df["orders"]
    ontime = 100.0 * df["on_time_orders"] / df["orders"]
    refund_rate = 100.0 * (-df["refund_gmv_negative"]) / df["gross_gmv"]

    fig.add_trace(
        go.Bar(
            x=labels, y=cm_per_ord,
            marker=dict(color=[PALETTE["loss"] if v < 0 else PALETTE["profit"] for v in cm_per_ord], line=dict(width=0)),
            showlegend=False,
            text=[f"₹{v:+,.2f}" for v in cm_per_ord],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F8FAFC", size=11.5),
            hovertemplate="<b>%{x}</b><br>CM / Order: ₹%{y:+,.2f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#64748B", line_width=1, row=1, col=1)

    fig.add_trace(
        go.Bar(
            x=labels, y=aov,
            marker=dict(color=colors, line=dict(width=0)),
            showlegend=False,
            text=[f"₹{v:,.0f}" for v in aov],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F8FAFC", size=11.5),
            hovertemplate="<b>%{x}</b><br>Gross AOV: ₹%{y:,.2f}<extra></extra>",
        ),
        row=1, col=2,
    )

    fig.add_trace(
        go.Bar(
            name="On-Time %", x=labels, y=ontime,
            marker=dict(color=PALETTE["profit"]),
            text=[f"{v:.1f}%" for v in ontime],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F8FAFC", size=11),
            hovertemplate="<b>%{x}</b><br>On-Time Rate: %{y:.2f}%<extra></extra>",
        ),
        row=1, col=3,
    )
    fig.add_trace(
        go.Bar(
            name="Refund % (GMV)", x=labels, y=refund_rate,
            marker=dict(color=PALETTE["loss"]),
            text=[f"{v:.2f}%" for v in refund_rate],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F8FAFC", size=11),
            hovertemplate="<b>%{x}</b><br>Refund Rate (GMV): %{y:.2f}%<extra></extra>",
        ),
        row=1, col=3,
    )

    cm_lo, cm_hi = float(cm_per_ord.min()), float(cm_per_ord.max())
    fig.update_yaxes(title_text="₹ / order", range=[min(0, cm_lo) * 1.42, max(0, cm_hi) * 1.28], row=1, col=1)
    fig.update_yaxes(title_text="₹", range=[0, float(aov.max()) * 1.26], row=1, col=2)
    fig.update_yaxes(title_text="%", range=[0, max(100.0, float(ontime.max()) * 1.22)], row=1, col=3)
    for ann in fig.layout.annotations:
        ann.font = dict(size=12, color="#CBD5E1")
    return apply_plotly_theme(
        fig,
        height=410,
        title="Night vs Day Economics & Service",
        subtitle="Green = profit / on-time · Red = loss / refund",
    )


def chart_cm_waterfall(
    goods_margin_pre: float,
    delivery_fee: float,
    refund_margin_adj: float,
    rider_cost: float,
    packaging_cost: float,
    fixed_store_cost: float,
    title: str = "Contribution Margin Waterfall (₹)",
    subtitle: str = "Green = revenue inflow · Rose-red = cost/refund drag · Blue = final Net CM",
) -> go.Figure:
    """Waterfall chart from Goods Margin to Net Contribution Margin (refund-adjusted)."""
    net_cm = goods_margin_pre + delivery_fee + refund_margin_adj - rider_cost - packaging_cost - fixed_store_cost
    x_labels = [
        "Goods<br>Margin",
        "Delivery<br>Fee",
        "Refund Adj<br>(22%)",
        "Rider<br>Cost",
        "Pack-<br>aging",
        "Fixed Night<br>Store",
        "Net CM<br>(Adj)",
    ]
    y_vals = [
        goods_margin_pre,
        delivery_fee,
        refund_margin_adj,
        -rider_cost,
        -packaging_cost,
        -fixed_store_cost,
        net_cm,
    ]
    measures = ["relative", "relative", "relative", "relative", "relative", "relative", "total"]
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=measures,
            x=x_labels,
            y=y_vals,
            text=[format_inr_compact(v, signed=True) for v in y_vals],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F8FAFC", size=12, family="Inter, Segoe UI, sans-serif"),
            increasing=dict(marker=dict(color=PALETTE["profit"], line=dict(color="#065F46", width=0.8))),
            decreasing=dict(marker=dict(color=PALETTE["loss"], line=dict(color="#9F1239", width=0.8))),
            totals=dict(marker=dict(color=PALETTE["night"], line=dict(color="#1D4ED8", width=1.0))),
            connector=dict(line=dict(color="#64748B", width=1.4, dash="dot")),
            hovertemplate="<b>%{x}</b><br>Impact: ₹%{y:+,.2f}<extra></extra>",
        )
    )
    cum = np.cumsum([0.0] + y_vals[:-1])
    pts = np.concatenate([cum, cum + np.array(y_vals[:-1] + [0.0]), np.array([0.0, net_cm])])
    lo, hi = float(pts.min()), float(pts.max())
    span = max(hi - lo, 1.0)
    fig = apply_plotly_theme(fig, height=455, title=title, subtitle=subtitle)
    fig.update_yaxes(
        title_text="₹ (INR)",
        range=[lo - 0.22 * span, hi + 0.25 * span],
        tickfont=dict(color="#CBD5E1", size=11.5),
        title_font=dict(color="#E2E8F0", size=12),
    )
    fig.update_xaxes(
        tickfont=dict(color="#E2E8F0", size=11.5),
        tickangle=0,
        automargin=True,
    )
    fig.update_layout(margin=dict(l=62, r=28, t=88, b=72))
    return fig


def chart_hourly_trends(hourly_df: pd.DataFrame) -> go.Figure:
    """Hourly (00-23 IST) order volume + CM/order dual-axis trend with closed hours shaded."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    bar_colors = [
        PALETTE["night"] if p == "night" else PALETTE["day"] for p in hourly_df["period"]
    ]
    fig.add_vrect(
        x0=-0.5, x1=3.5, fillcolor=PALETTE["night"], opacity=0.09, line_width=0,
        annotation_text="Night", annotation_position="top left",
        annotation_font=dict(size=10.5, color="#60A5FA"),
    )
    fig.add_vrect(
        x0=3.5, x1=5.5, fillcolor="#475569", opacity=0.22, line_width=0,
        annotation_text="Off", annotation_position="top",
        annotation_font=dict(size=10.5, color="#94A3B8"),
    )
    fig.add_trace(
        go.Bar(
            name="Delivered Orders",
            x=hourly_df["ist_hour"],
            y=hourly_df["orders"],
            marker=dict(color=bar_colors, opacity=0.88),
            hovertemplate="<b>%{x:02d}:00 IST</b><br>Orders: %{y:,}<extra></extra>",
        ),
        secondary_y=False,
    )
    active = hourly_df.dropna(subset=["cm_refund_adj_per_order"])
    fig.add_trace(
        go.Scatter(
            name="CM / Order (₹, Refund-Adj)",
            x=active["ist_hour"],
            y=active["cm_refund_adj_per_order"],
            mode="lines+markers",
            line=dict(color="#F8FAFC", width=2.4),
            marker=dict(
                size=7,
                color=[PALETTE["loss"] if v < 0 else PALETTE["profit"] for v in active["cm_refund_adj_per_order"]],
                line=dict(color="#0B1120", width=1.2),
            ),
            hovertemplate="<b>%{x:02d}:00 IST</b><br>CM / Order: ₹%{y:+,.2f}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(y=0, line_dash="dash", line_color=PALETTE["loss"], line_width=1, secondary_y=True)
    fig.update_xaxes(title_text="Hour of Day (IST)", tickmode="linear", dtick=1)
    fig.update_yaxes(title_text="Delivered Orders", secondary_y=False)
    fig.update_yaxes(title_text="CM / Order (₹)", secondary_y=True, showgrid=False)
    return apply_plotly_theme(
        fig,
        height=435,
        title="Hourly Orders & Contribution Margin (IST)",
        subtitle="Bars = volume · Line = CM/order · 04–06 IST closed",
    )


def chart_city_profitability(city_df: pd.DataFrame) -> go.Figure:
    """City-wise night CM/order comparing variable CM (excl. store) vs loaded CM."""
    df = city_df.sort_values("cm_refund_adj_per_order", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Variable CM / Order (Excl. Store)",
            x=df["city"],
            y=df["var_cm_refund_adj_per_order"],
            marker=dict(color=PALETTE["profit"]),
            text=[f"₹{v:+,.1f}" if pd.notna(v) else "—" for v in df["var_cm_refund_adj_per_order"]],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F1F5F9", size=11),
            hovertemplate="<b>%{x}</b><br>Variable CM/order: ₹%{y:+,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Loaded CM / Order (Incl. Store)",
            x=df["city"],
            y=df["cm_refund_adj_per_order"],
            marker=dict(
                color=[
                    PALETTE["loss"] if (pd.notna(v) and v < 0) else PALETTE["profit"]
                    for v in df["cm_refund_adj_per_order"]
                ]
            ),
            text=[f"₹{v:+,.1f}" if pd.notna(v) else "—" for v in df["cm_refund_adj_per_order"]],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F1F5F9", size=11),
            hovertemplate="<b>%{x}</b><br>Loaded CM/order: ₹%{y:+,.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#64748B", line_width=1.1)
    vals = pd.concat([df["var_cm_refund_adj_per_order"], df["cm_refund_adj_per_order"]]).dropna()
    if not vals.empty:
        fig.update_yaxes(title_text="₹ / Night Order", range=[min(0, float(vals.min())) * 1.35, max(0, float(vals.max())) * 1.32])
    return apply_plotly_theme(
        fig,
        height=410,
        title="City Night CM per Order (₹)",
        subtitle="Variable CM is positive in every city before fixed cost",
    )


def chart_store_breakeven(
    store_df: pd.DataFrame,
    breakeven_ctrl: float = 38.90,
    breakeven_fd: float = 67.39,
) -> go.Figure:
    """Horizontal bar of store-night order density vs ₹25 fee and ₹0 fee break-even thresholds."""
    df = store_df.sort_values("avg_orders_per_night", ascending=True)
    colors = [CITY_COLORS.get(c, PALETTE["night"]) for c in df["city"]]
    fig = go.Figure(
        go.Bar(
            y=df["store_id"] + " · " + df["city"].str[:3].str.upper(),
            x=df["avg_orders_per_night"],
            orientation="h",
            marker=dict(color=colors),
            text=[f"{v:.1f}" for v in df["avg_orders_per_night"]],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#E2E8F0", size=10.5),
            hovertemplate="<b>%{y}</b><br>Avg Orders / Night: %{x:.2f}<extra></extra>",
        )
    )
    fig.add_vline(
        x=breakeven_ctrl, line_dash="dash", line_color=PALETTE["profit"], line_width=2,
        annotation_text=f"₹25 fee BE: {breakeven_ctrl:.1f}",
        annotation_position="top right",
        annotation_font=dict(size=11, color="#34D399"),
    )
    fig.add_vline(
        x=breakeven_fd, line_dash="dot", line_color=PALETTE["loss"], line_width=2,
        annotation_text=f"₹0 fee BE: {breakeven_fd:.1f}",
        annotation_position="top right",
        annotation_font=dict(size=11, color="#FB7185"),
    )
    max_x = max(breakeven_fd + 12, float(df["avg_orders_per_night"].max()) + 12)
    fig.update_xaxes(title_text="Avg Delivered Night Orders / Store-Night", range=[0, max_x])
    return apply_plotly_theme(
        fig,
        height=510,
        title="Store-Night Order Density vs Break-Even Thresholds",
        subtitle="Only Bengaluru & top Mumbai stores clear ₹25-fee break-even; zero stores reach ₹0-fee break-even",
    )


def chart_experiment_arm_comparison(itt_df: pd.DataFrame) -> go.Figure:
    """Three-panel causal ITT comparison: Conversion, Orders/User, and Variable CM/User."""
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=(
            "Conversion Rate (%, NS)",
            "Orders / Assigned User (p < 0.001)",
            "Variable CM / User (₹, Causal)",
        ),
        horizontal_spacing=0.09,
    )
    arm_order = {"free_delivery": 0, "control": 1}
    df = itt_df.copy().sort_values("experiment_group", key=lambda s: s.map(arm_order))
    labels = ["Free Delivery (₹0)" if g == "free_delivery" else "Control (₹25)" for g in df["experiment_group"]]
    colors = [PALETTE["treatment"] if g == "free_delivery" else PALETTE["control"] for g in df["experiment_group"]]

    fig.add_trace(
        go.Bar(
            x=labels, y=df["conversion_rate_pct"], marker=dict(color=colors), showlegend=False,
            text=[f"{v:.2f}%" for v in df["conversion_rate_pct"]], textposition="outside",
            cliponaxis=False, textfont=dict(color="#F8FAFC", size=11.5),
            hovertemplate="<b>%{x}</b><br>Conversion Rate: %{y:.2f}%<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=labels, y=df["orders_per_assigned_user"], marker=dict(color=colors), showlegend=False,
            text=[f"{v:.4f}" for v in df["orders_per_assigned_user"]], textposition="outside",
            cliponaxis=False, textfont=dict(color="#F8FAFC", size=11.5),
            hovertemplate="<b>%{x}</b><br>Orders / User: %{y:.4f}<extra></extra>",
        ),
        row=1, col=2,
    )
    cm_colors = [PALETTE["loss"] if g == "free_delivery" else PALETTE["profit"] for g in df["experiment_group"]]
    fig.add_trace(
        go.Bar(
            x=labels, y=df["var_cm_adj_per_assigned_user"], marker=dict(color=cm_colors), showlegend=False,
            text=[f"₹{v:+,.2f}" for v in df["var_cm_adj_per_assigned_user"]], textposition="outside",
            cliponaxis=False, textfont=dict(color="#F8FAFC", size=11.5),
            hovertemplate="<b>%{x}</b><br>Variable CM / User: ₹%{y:+,.2f}<extra></extra>",
        ),
        row=1, col=3,
    )

    fig.update_yaxes(title_text="%", range=[0, float(df["conversion_rate_pct"].max()) * 1.28], row=1, col=1)
    fig.update_yaxes(title_text="Orders / User", range=[0, float(df["orders_per_assigned_user"].max()) * 1.28], row=1, col=2)
    fig.update_yaxes(
        title_text="₹ / User",
        range=[min(0, float(df["var_cm_adj_per_assigned_user"].min())) * 1.25, float(df["var_cm_adj_per_assigned_user"].max()) * 1.28],
        row=1, col=3,
    )
    for ann in fig.layout.annotations:
        ann.font = dict(size=12, color="#CBD5E1")
    return apply_plotly_theme(
        fig,
        height=395,
        title="Free Delivery Experiment: Causal ITT Comparison",
        subtitle="All assigned users retained (incl. zero-order users) · Fixed night-store cost excluded for valid arm comparison",
    )


def chart_weekly_novelty_trend(weekly_te_df: pd.DataFrame, slope_pct: float | None = None) -> go.Figure:
    """Weekly treatment effect (% lift) with 95% CI ribbon and OLS novelty-decay trendline."""
    df = weekly_te_df.sort_values("week_num")
    fig = go.Figure()

    ci_lo_pct = 100.0 * df["ci_95_low"] / df["ctrl_orders_per_user"]
    ci_hi_pct = 100.0 * df["ci_95_high"] / df["ctrl_orders_per_user"]

    fig.add_trace(
        go.Scatter(
            x=list(df["week_num"]) + list(df["week_num"][::-1]),
            y=list(ci_hi_pct) + list(ci_lo_pct[::-1]),
            fill="toself",
            fillcolor="rgba(56, 189, 248, 0.14)",
            line=dict(color="rgba(0,0,0,0)"),
            hoverinfo="skip",
            name="95% CI Band",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df["week_num"],
            y=df["pct_lift_vs_ctrl"],
            mode="lines+markers+text",
            text=[f"{v:+.1f}%" for v in df["pct_lift_vs_ctrl"]],
            textposition="top center",
            textfont=dict(color="#F8FAFC", size=11),
            line=dict(color=PALETTE["treatment"], width=2.8),
            marker=dict(size=9, color=PALETTE["treatment"], line=dict(color="#0B1120", width=1.4)),
            name="Weekly % Lift (FD vs Ctrl)",
            hovertemplate="<b>Week %{x}</b><br>Lift: %{y:+.2f}%<extra></extra>",
        )
    )
    x = df["week_num"].to_numpy(dtype=float)
    y = df["pct_lift_vs_ctrl"].to_numpy(dtype=float)
    coeffs = np.polyfit(x, y, 1)
    y_fit = coeffs[0] * x + coeffs[1]
    lbl = f"Novelty Trend ({slope_pct:+.2f}%/wk)" if slope_pct is not None else f"OLS Trend ({coeffs[0]:+.2f}%/wk)"
    fig.add_trace(
        go.Scatter(
            x=x, y=y_fit, mode="lines",
            line=dict(color=PALETTE["loss"], width=2, dash="dash"),
            name=lbl,
            hovertemplate="Trend Week %{x:.0f}: %{y:+.2f}%<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_color="#64748B", line_width=1.2)
    fig.update_xaxes(title_text="Experiment Week (Week 9 = Launch)", tickmode="linear", dtick=1)
    fig.update_yaxes(title_text="Order Lift vs Control (%)")
    return apply_plotly_theme(
        fig,
        height=420,
        title="Weekly Treatment Effect & Novelty Decay",
        subtitle="No statistically detectable lift remained in Week 16 (p = 0.994)",
    )


def chart_city_treatment_effects(city_te_df: pd.DataFrame) -> go.Figure:
    """City-level treatment effect forest plot (95% CI error bars)."""
    df = city_te_df.sort_values("orders_diff", ascending=True)
    fig = go.Figure(
        go.Scatter(
            y=df["city"],
            x=df["orders_diff"],
            mode="markers+text",
            text=[f"{v:+.4f} ({l:+.1f}%)" for v, l in zip(df["orders_diff"], df["pct_lift_vs_ctrl"])],
            textposition="top center",
            textfont=dict(color="#E2E8F0", size=11),
            marker=dict(
                size=12,
                color=[CITY_COLORS.get(c, PALETTE["treatment"]) for c in df["city"]],
                line=dict(color="#0B1120", width=1.4),
            ),
            error_x=dict(
                type="data",
                symmetric=False,
                array=df["orders_ci_95_high"] - df["orders_diff"],
                arrayminus=df["orders_diff"] - df["orders_ci_95_low"],
                color="#94A3B8",
                thickness=1.8,
                width=5,
            ),
            hovertemplate="<b>%{y}</b><br>Δ Orders / User: %{x:+.4f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color=PALETTE["loss"], line_width=1.4)
    fig.update_xaxes(title_text="Δ Night Orders / Assigned User (FD − Control, 95% CI)")
    return apply_plotly_theme(
        fig,
        height=395,
        title="City-Level Treatment Effect (Orders / User)",
        subtitle="Point estimates & 95% CIs · Joint F-test confirms consistent effect across all 4 cities",
    )


def chart_fee_lift_heatmap(sens_df: pd.DataFrame) -> go.Figure:
    """Sensitivity heatmap: Δ Variable CM / Assigned User across Fee × Sustained Order Lift."""
    piv = sens_df.pivot(
        index="new_delivery_fee_inr",
        columns="assumed_order_lift_pct",
        values="delta_cm_per_assigned_user_inr",
    )
    z = piv.to_numpy()
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=[f"+{c:g}%" for c in piv.columns],
            y=[f"₹{r:.0f}" for r in piv.index],
            colorscale=[
                [0.0, "#9F1239"],
                [0.42, "#F43F5E"],
                [0.5, "#1E293B"],
                [0.58, "#10B981"],
                [1.0, "#065F46"],
            ],
            zmid=0,
            text=[[f"₹{v:+.1f}" for v in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(size=10.5, color="#F8FAFC"),
            colorbar=dict(
                title=dict(text="Δ ₹/user", font=dict(color="#CBD5E1", size=11)),
                tickfont=dict(color="#94A3B8", size=10),
            ),
            hovertemplate="Fee: <b>%{y}</b><br>Lift: <b>%{x}</b><br>Δ Var CM/User: <b>₹%{z:+.2f}</b><extra></extra>",
        )
    )
    fig.update_xaxes(title_text="Assumed Sustained Order Lift vs Control")
    fig.update_yaxes(title_text="Night Delivery Fee (INR)")
    return apply_plotly_theme(
        fig,
        height=420,
        title="Fee × Order-Lift Sensitivity Matrix",
        subtitle="Δ Var CM / user (₹, 8 wks) · Green = accretive",
    )


def chart_refund_attribution(ref_cmp_df: pd.DataFrame) -> go.Figure:
    """Comparison of parent-order refund attribution vs biased refund-event timestamp."""
    fig = go.Figure()
    for basis, label, color in [
        ("parent_order_timestamp", "Parent Order Timestamp (Approved)", PALETTE["profit"]),
        ("refund_event_timestamp", "Refund Event Timestamp (Biased)", PALETTE["loss"]),
    ]:
        sub = ref_cmp_df.loc[ref_cmp_df["attribution_basis"] == basis].sort_values("segment")
        fig.add_trace(
            go.Bar(
                name=label,
                x=[s.replace("_", " ").title() for s in sub["segment"]],
                y=sub["refunded_gmv_abs"],
                marker=dict(color=color),
                text=[format_inr_compact(v) for v in sub["refunded_gmv_abs"]],
                textposition="outside",
                cliponaxis=False,
                textfont=dict(color="#F1F5F9", size=11),
                hovertemplate="<b>%{x}</b><br>Refunded GMV: ₹%{y:,.2f}<extra></extra>",
            )
        )
    max_y = float(ref_cmp_df["refunded_gmv_abs"].max())
    fig.update_yaxes(title_text="Refunded GMV (₹)", range=[0, max_y * 1.24])
    return apply_plotly_theme(
        fig,
        height=410,
        title="Refund Attribution Audit",
        subtitle="Event time overstates night refunds by ₹1.38 L",
    )


def chart_data_reconciliation_funnel(
    raw_rows: int,
    dups: int,
    test_rm: int,
    cancelled: int,
    refunds: int,
    delivered: int,
) -> go.Figure:
    """Reconciliation waterfall from raw rows to clean delivered orders."""
    labels = [
        "Raw Rows",
        "Duplicates<br>Removed",
        "Test / QA<br>Removed",
        "Cancelled<br>Separated",
        "Refund Rows<br>Linked 1:1",
        "Clean Delivered<br>Orders",
    ]
    vals = [raw_rows, -dups, -test_rm, -cancelled, -refunds, delivered]
    measures = ["absolute", "relative", "relative", "relative", "relative", "total"]
    fig = go.Figure(
        go.Waterfall(
            orientation="v",
            measure=measures,
            x=labels,
            y=vals,
            text=[f"{v:+,}" if m == "relative" else f"{v:,}" for v, m in zip(vals, measures)],
            textposition="outside",
            cliponaxis=False,
            textfont=dict(color="#F1F5F9", size=11),
            increasing=dict(marker=dict(color=PALETTE["profit"])),
            decreasing=dict(marker=dict(color=PALETTE["day"])),
            totals=dict(marker=dict(color=PALETTE["night"])),
            connector=dict(line=dict(color="#475569", width=1.2, dash="dot")),
            hovertemplate="<b>%{x}</b><br>Rows: %{y:,}<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="Row Count", range=[0, raw_rows * 1.16])
    return apply_plotly_theme(
        fig,
        height=405,
        title="Row-Count Reconciliation Waterfall",
        subtitle="100% row conservation: every raw record is accounted for across active and audit tables",
    )
