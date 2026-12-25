"""Reusable Plotly chart builders for the Zippto Night Owl CFO dashboard."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dashboard.styles import CITY_COLORS, PALETTE, apply_plotly_theme


def chart_night_vs_day_comparison(period_df: pd.DataFrame) -> go.Figure:
    """Side-by-side comparison of CM/order, AOV, On-Time %, and Refund Rate."""
    fig = make_subplots(
        rows=1,
        cols=3,
        subplot_titles=("CM / Order (₹, Refund-Adj)", "Avg Order Value (₹, Gross)", "On-Time % vs Refund %"),
        horizontal_spacing=0.10,
    )
    order_map = {"night": 0, "day": 1}
    df = period_df.copy().sort_values("period", key=lambda s: s.map(order_map))
    labels = ["Night (00–04 IST)" if p == "night" else "Day (06–23 IST)" for p in df["period"]]
    colors = [PALETTE["night"] if p == "night" else PALETTE["day"] for p in df["period"]]

    cm_per_ord = df["cm_refund_adj"] / df["orders"]
    aov = df["gross_gmv"] / df["orders"]
    ontime = 100.0 * df["on_time_orders"] / df["orders"]
    refund_rate = 100.0 * (-df["refund_gmv_negative"]) / df["gross_gmv"]

    fig.add_trace(
        go.Bar(
            x=labels, y=cm_per_ord, marker_color=colors, showlegend=False,
            text=[f"₹{v:+,.2f}" for v in cm_per_ord], textposition="outside",
            hovertemplate="%{x}<br>CM/order: ₹%{y:,.2f}<extra></extra>",
        ),
        row=1, col=1,
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#94A3B8", row=1, col=1)

    fig.add_trace(
        go.Bar(
            x=labels, y=aov, marker_color=colors, showlegend=False,
            text=[f"₹{v:,.0f}" for v in aov], textposition="outside",
            hovertemplate="%{x}<br>Gross AOV: ₹%{y:,.2f}<extra></extra>",
        ),
        row=1, col=2,
    )

    fig.add_trace(
        go.Bar(
            name="On-Time %", x=labels, y=ontime, marker_color=PALETTE["profit"],
            text=[f"{v:.1f}%" for v in ontime], textposition="outside",
            hovertemplate="%{x}<br>On-Time: %{y:.2f}%<extra></extra>",
        ),
        row=1, col=3,
    )
    fig.add_trace(
        go.Bar(
            name="Refund % (GMV)", x=labels, y=refund_rate, marker_color=PALETTE["loss"],
            text=[f"{v:.2f}%" for v in refund_rate], textposition="outside",
            hovertemplate="%{x}<br>Refund Rate: %{y:.2f}%<extra></extra>",
        ),
        row=1, col=3,
    )
    fig.update_yaxes(title_text="₹ / order", row=1, col=1)
    fig.update_yaxes(title_text="₹", row=1, col=2)
    fig.update_yaxes(title_text="%", row=1, col=3)
    return apply_plotly_theme(fig, height=380, title="Night vs Day Unit Economics & Service KPIs")


def chart_cm_waterfall(
    goods_margin_pre: float,
    delivery_fee: float,
    refund_margin_adj: float,
    rider_cost: float,
    packaging_cost: float,
    fixed_store_cost: float,
    title: str = "Contribution Margin Waterfall (₹)",
) -> go.Figure:
    """Waterfall chart from Goods Margin to Net Contribution Margin (refund-adjusted)."""
    net_cm = goods_margin_pre + delivery_fee + refund_margin_adj - rider_cost - packaging_cost - fixed_store_cost
    x_labels = [
        "Goods Margin<br>22% × (GMV−Disc)",
        "Delivery Fee<br>Revenue",
        "Refund Margin<br>Impact (22%)",
        "Rider Cost",
        "Packaging<br>Cost",
        "Fixed Night<br>Store Cost",
        "Net CM<br>(Refund-Adj)",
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
            text=[f"₹{v / 1e5:+,.2f}L" if abs(v) >= 1e5 else f"₹{v:+,.0f}" for v in y_vals],
            textposition="outside",
            increasing={"marker": {"color": PALETTE["profit"]}},
            decreasing={"marker": {"color": PALETTE["loss"]}},
            totals={"marker": {"color": PALETTE["night"] if net_cm >= 0 else PALETTE["loss"]}},
            connector={"line": {"color": "#CBD5E1", "width": 1.2}},
            hovertemplate="%{x}<br>₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="₹ (INR)")
    return apply_plotly_theme(fig, height=410, title=title)


def chart_hourly_trends(hourly_df: pd.DataFrame) -> go.Figure:
    """Hourly (00-23 IST) order volume + CM/order dual-axis chart with closed hours shaded."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    bar_colors = [
        PALETTE["night"] if p == "night" else PALETTE["day"] for p in hourly_df["period"]
    ]
    fig.add_vrect(
        x0=-0.5, x1=3.5, fillcolor=PALETTE["night"], opacity=0.07, line_width=0,
        annotation_text="Night Owl (00–04 IST)", annotation_position="top left",
    )
    fig.add_vrect(
        x0=3.5, x1=5.5, fillcolor="#94A3B8", opacity=0.14, line_width=0,
        annotation_text="Closed (04–06)", annotation_position="top",
    )
    fig.add_trace(
        go.Bar(
            name="Delivered Orders",
            x=hourly_df["ist_hour"],
            y=hourly_df["orders"],
            marker_color=bar_colors,
            hovertemplate="Hour %{x:02d}:00 IST<br>Orders: %{y:,}<extra></extra>",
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
            line=dict(color="#0F172A", width=2.4),
            marker=dict(size=7),
            hovertemplate="Hour %{x:02d}:00 IST<br>CM/order: ₹%{y:+,.2f}<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#EF4444", secondary_y=True)
    fig.update_xaxes(title_text="Hour of Day (IST)", tickmode="linear", dtick=1)
    fig.update_yaxes(title_text="Delivered Orders", secondary_y=False)
    fig.update_yaxes(title_text="CM / Order (₹)", secondary_y=True)
    return apply_plotly_theme(fig, height=420, title="Hourly Order Volume & Contribution Margin (IST)")


def chart_city_profitability(city_df: pd.DataFrame) -> go.Figure:
    """City-wise night CM/order (variable vs fully-loaded)."""
    df = city_df.sort_values("cm_refund_adj_per_order", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Variable CM / Order (Excl. Fixed Store)",
            x=df["city"],
            y=df["var_cm_refund_adj_per_order"],
            marker_color=PALETTE["profit"],
            text=[f"₹{v:+,.2f}" if pd.notna(v) else "—" for v in df["var_cm_refund_adj_per_order"]],
            textposition="outside",
            hovertemplate="%{x}<br>Var CM/order: ₹%{y:+,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Loaded CM / Order (Incl. Fixed Store)",
            x=df["city"],
            y=df["cm_refund_adj_per_order"],
            marker_color=[PALETTE["loss"] if (pd.notna(v) and v < 0) else PALETTE["profit"] for v in df["cm_refund_adj_per_order"]],
            text=[f"₹{v:+,.2f}" if pd.notna(v) else "—" for v in df["cm_refund_adj_per_order"]],
            textposition="outside",
            hovertemplate="%{x}<br>Loaded CM/order: ₹%{y:+,.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#64748B")
    fig.update_yaxes(title_text="₹ / Night Order")
    return apply_plotly_theme(fig, height=390, title="City-Wise Night Contribution Margin per Order (Variable vs Loaded)")


def chart_store_breakeven(store_df: pd.DataFrame, breakeven_ctrl: float = 38.90, breakeven_fd: float = 67.39) -> go.Figure:
    """Store-level avg nightly order density vs break-even thresholds."""
    df = store_df.sort_values("avg_orders_per_night", ascending=True)
    colors = [CITY_COLORS.get(c, PALETTE["neutral"]) for c in df["city"]]
    fig = go.Figure(
        go.Bar(
            y=df["store_id"] + " (" + df["city"].str[:3].str.upper() + ")",
            x=df["avg_orders_per_night"],
            orientation="h",
            marker_color=colors,
            text=[f"{v:.1f}" for v in df["avg_orders_per_night"]],
            textposition="outside",
            hovertemplate="%{y}<br>Orders/night: %{x:.2f}<extra></extra>",
        )
    )
    fig.add_vline(
        x=breakeven_ctrl, line_dash="dash", line_color=PALETTE["profit"], line_width=2,
        annotation_text=f"₹25 fee BE ({breakeven_ctrl:.1f})", annotation_position="top right",
    )
    fig.add_vline(
        x=breakeven_fd, line_dash="dot", line_color=PALETTE["loss"], line_width=2,
        annotation_text=f"₹0 fee BE ({breakeven_fd:.1f})", annotation_position="bottom right",
    )
    fig.update_xaxes(title_text="Avg Delivered Night Orders / Store-Night", range=[0, max(breakeven_fd + 10, df["avg_orders_per_night"].max() + 10)])
    return apply_plotly_theme(fig, height=480, title="Store-Night Order Density vs Break-Even Thresholds")


def chart_experiment_arm_comparison(itt_df: pd.DataFrame) -> go.Figure:
    """Treatment vs Control ITT comparison (Conversion, Orders/User, Var CM/User)."""
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=(
            "Conversion Rate (%, ITT)",
            "Night Orders / Assigned User (ITT)",
            "Variable CM / User (₹, Causal)",
        ),
        horizontal_spacing=0.10,
    )
    arm_order = {"free_delivery": 0, "control": 1}
    df = itt_df.copy().sort_values("experiment_group", key=lambda s: s.map(arm_order))
    labels = ["Free Delivery (₹0)" if g == "free_delivery" else "Control (₹25)" for g in df["experiment_group"]]
    colors = [PALETTE["treatment"] if g == "free_delivery" else PALETTE["control"] for g in df["experiment_group"]]

    fig.add_trace(
        go.Bar(
            x=labels, y=df["conversion_rate_pct"], marker_color=colors, showlegend=False,
            text=[f"{v:.2f}%" for v in df["conversion_rate_pct"]], textposition="outside",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Bar(
            x=labels, y=df["orders_per_assigned_user"], marker_color=colors, showlegend=False,
            text=[f"{v:.4f}" for v in df["orders_per_assigned_user"]], textposition="outside",
        ),
        row=1, col=2,
    )
    fig.add_trace(
        go.Bar(
            x=labels, y=df["var_cm_adj_per_assigned_user"], marker_color=colors, showlegend=False,
            text=[f"₹{v:+,.2f}" for v in df["var_cm_adj_per_assigned_user"]], textposition="outside",
        ),
        row=1, col=3,
    )
    fig.update_yaxes(title_text="%", row=1, col=1)
    fig.update_yaxes(title_text="Orders / User", row=1, col=2)
    fig.update_yaxes(title_text="₹ / User", row=1, col=3)
    return apply_plotly_theme(fig, height=370, title="Free Delivery Experiment: Causal ITT Metrics (Includes Zero-Order Users)")


def chart_weekly_novelty_trend(weekly_te_df: pd.DataFrame, slope_pct: float | None = None) -> go.Figure:
    """Weekly treatment effect (% lift & abs diff) showing novelty decay from Wk 9 to Wk 16."""
    df = weekly_te_df.sort_values("week_num")
    fig = go.Figure()

    # 95% CI ribbon on absolute diff/user converted to % relative to control week mean
    ci_lo_pct = 100.0 * df["ci_95_low"] / df["ctrl_orders_per_user"]
    ci_hi_pct = 100.0 * df["ci_95_high"] / df["ctrl_orders_per_user"]

    fig.add_trace(
        go.Scatter(
            x=list(df["week_num"]) + list(df["week_num"][::-1]),
            y=list(ci_hi_pct) + list(ci_lo_pct[::-1]),
            fill="toself",
            fillcolor="rgba(14, 165, 233, 0.16)",
            line=dict(color="rgba(255,255,255,0)"),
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
            line=dict(color=PALETTE["treatment"], width=2.8),
            marker=dict(size=9),
            name="Weekly % Lift (FD vs Ctrl)",
            hovertemplate="Week %{x}<br>Lift: %{y:+.2f}%<extra></extra>",
        )
    )
    # OLS trend line
    x = df["week_num"].to_numpy(dtype=float)
    y = df["pct_lift_vs_ctrl"].to_numpy(dtype=float)
    coeffs = np.polyfit(x, y, 1)
    y_fit = coeffs[0] * x + coeffs[1]
    slope_label = f"OLS Trend ({slope_pct:+.2f}%/wk)" if slope_pct is not None else f"OLS Trend ({coeffs[0]:+.2f}%/wk)"
    fig.add_trace(
        go.Scatter(
            x=x, y=y_fit, mode="lines",
            line=dict(color=PALETTE["loss"], width=2, dash="dash"),
            name=slope_label,
        )
    )
    fig.add_hline(y=0, line_color="#64748B", line_width=1.2)
    fig.update_xaxes(title_text="Experiment Week (Week 9 = Launch)", tickmode="linear", dtick=1)
    fig.update_yaxes(title_text="Order Lift vs Control (%)")
    return apply_plotly_theme(fig, height=400, title="Weekly Treatment Effect & Novelty Decay (Weeks 9–16)")


def chart_city_treatment_effects(city_te_df: pd.DataFrame) -> go.Figure:
    """City-level treatment effect on orders/user with 95% CI error bars."""
    df = city_te_df.sort_values("orders_diff", ascending=True)
    fig = go.Figure(
        go.Scatter(
            y=df["city"],
            x=df["orders_diff"],
            mode="markers+text",
            text=[f"{v:+.4f} ({l:+.1f}%)" for v, l in zip(df["orders_diff"], df["pct_lift_vs_ctrl"])],
            textposition="top center",
            marker=dict(size=11, color=[CITY_COLORS.get(c, PALETTE["treatment"]) for c in df["city"]]),
            error_x=dict(
                type="data",
                symmetric=False,
                array=df["orders_ci_95_high"] - df["orders_diff"],
                arrayminus=df["orders_diff"] - df["orders_ci_95_low"],
                color="#475569",
                thickness=1.8,
            ),
            hovertemplate="%{y}<br>Δ Orders/User: %{x:+.4f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line_dash="dash", line_color=PALETTE["loss"])
    fig.update_xaxes(title_text="Δ Night Orders / Assigned User (FD − Control, 95% CI)")
    return apply_plotly_theme(fig, height=340, title="City-Level Treatment Effect (Orders / User, 95% CI)")


def chart_fee_lift_heatmap(sens_df: pd.DataFrame) -> go.Figure:
    """Sensitivity heatmap: Δ Variable CM / Assigned User across Fee × Order Lift."""
    piv = sens_df.pivot(index="new_delivery_fee_inr", columns="assumed_order_lift_pct", values="delta_cm_per_assigned_user_inr")
    z = piv.to_numpy()
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=[f"+{c:g}%" for c in piv.columns],
            y=[f"₹{r:.0f}" for r in piv.index],
            colorscale="RdYlGn",
            zmid=0,
            text=[[f"₹{v:+.1f}" for v in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(size=11),
            colorbar=dict(title="Δ ₹/user"),
            hovertemplate="Fee: %{y}<br>Lift: %{x}<br>Δ Var CM/User: ₹%{z:+.2f}<extra></extra>",
        )
    )
    fig.update_xaxes(title_text="Assumed Sustained Order Lift vs Control")
    fig.update_yaxes(title_text="Night Delivery Fee (INR)")
    return apply_plotly_theme(fig, height=390, title="Fee × Order-Lift Sensitivity: Δ Variable CM / Assigned User (8 Weeks)")


def chart_refund_attribution(ref_cmp_df: pd.DataFrame) -> go.Figure:
    """Grouped bar showing why parent-order refund attribution differs from event timestamp."""
    fig = go.Figure()
    for basis, label, color in [
        ("parent_order_timestamp", "Parent Order Timestamp (Approved)", PALETTE["profit"]),
        ("refund_event_timestamp", "Raw Refund Event Timestamp (Biased)", PALETTE["loss"]),
    ]:
        sub = ref_cmp_df.loc[ref_cmp_df["attribution_basis"] == basis].sort_values("segment")
        fig.add_trace(
            go.Bar(
                name=label,
                x=sub["segment"],
                y=sub["refunded_gmv_abs"],
                marker_color=color,
                text=[f"₹{v / 1e5:.2f}L" for v in sub["refunded_gmv_abs"]],
                textposition="outside",
                hovertemplate="%{x}<br>Refunded GMV: ₹%{y:,.2f}<extra></extra>",
            )
        )
    fig.update_yaxes(title_text="Refunded GMV (₹)")
    return apply_plotly_theme(fig, height=360, title="Refund Attribution Audit: Parent Placement vs Refund Event Time")


def chart_data_reconciliation_funnel(raw_rows: int, dups: int, test_rm: int, cancelled: int, refunds: int, delivered: int) -> go.Figure:
    """Waterfall/funnel reconciling 340,249 raw rows to 316,981 delivered orders."""
    labels = ["Raw Rows", "Duplicate Rows<br>Removed", "Test / QA<br>Removed", "Cancelled<br>Separated", "Refund Rows<br>Linked 1:1", "Clean Delivered<br>Orders"]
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
            decreasing={"marker": {"color": PALETTE["day"]}},
            totals={"marker": {"color": PALETTE["profit"]}},
            connector={"line": {"color": "#CBD5E1"}},
        )
    )
    fig.update_yaxes(title_text="Row Count", range=[0, raw_rows * 1.12])
    return apply_plotly_theme(fig, height=380, title="Data Cleaning Row-Count Reconciliation (100% Conserved)")
