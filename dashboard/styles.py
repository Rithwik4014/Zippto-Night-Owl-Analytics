"""Shared visual styling, INR formatting helpers, and Plotly theme for Zippto Night Owl."""
from __future__ import annotations

import streamlit as st
import plotly.graph_objects as go

# Colorblind-safe, CFO-ready palette
PALETTE = {
    "night": "#3B82F6",       # Royal Blue (Night Owl)
    "day": "#F59E0B",         # Amber (Daytime)
    "profit": "#10B981",      # Emerald (Positive / Profit)
    "loss": "#EF4444",        # Coral Red (Negative / Loss)
    "neutral": "#64748B",     # Slate
    "control": "#475569",     # Dark Slate
    "treatment": "#0EA5E9",   # Sky Blue
    "fixed": "#8B5CF6",       # Violet (Fixed store cost)
    "bg_card": "#0F172A",
    "border": "#1E293B",
    "text_muted": "#94A3B8",
}

CITY_COLORS = {
    "Bengaluru": "#10B981",
    "Mumbai": "#3B82F6",
    "Gurugram": "#F59E0B",
    "Hyderabad": "#EF4444",
}


def inject_custom_css() -> None:
    """Inject clean executive CSS compatible with both light and dark Streamlit themes."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 1400px;
        }
        .kpi-card {
            background: rgba(15, 23, 42, 0.04);
            border: 1px solid rgba(100, 116, 139, 0.25);
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            height: 100%;
        }
        .kpi-label {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.25rem;
        }
        .kpi-value {
            font-size: 1.55rem;
            font-weight: 700;
            line-height: 1.2;
            margin-bottom: 0.2rem;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
        }
        .kpi-sub-pos { color: #059669; font-weight: 600; }
        .kpi-sub-neg { color: #DC2626; font-weight: 600; }
        .exec-banner {
            border-left: 4px solid #3B82F6;
            background: rgba(59, 130, 246, 0.08);
            padding: 1rem 1.2rem;
            border-radius: 0 10px 10px 0;
            margin: 0.6rem 0 1.2rem 0;
        }
        .warn-banner {
            border-left: 4px solid #EF4444;
            background: rgba(239, 68, 68, 0.08);
            padding: 0.9rem 1.15rem;
            border-radius: 0 10px 10px 0;
            margin: 0.6rem 0 1rem 0;
        }
        .source-badge {
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
            background: rgba(16, 185, 129, 0.14);
            color: #059669;
            margin-bottom: 0.6rem;
        }
        .source-badge-demo {
            background: rgba(245, 158, 11, 0.16);
            color: #B45309;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, subtitle: str = "", tone: str = "neutral") -> str:
    """Return HTML markup for a clean executive KPI card."""
    sub_cls = "kpi-sub"
    if tone == "pos":
        sub_cls = "kpi-sub kpi-sub-pos"
    elif tone == "neg":
        sub_cls = "kpi-sub kpi-sub-neg"
    return (
        f'<div class="kpi-card">'
        f'<div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div>'
        f'<div class="{sub_cls}">{subtitle}</div>'
        f'</div>'
    )


def format_inr(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Format a number in Indian Rupee notation (e.g., ₹20,60,800.00)."""
    sign = ""
    if value < 0:
        sign = "−"
    elif signed and value > 0:
        sign = "+"
    abs_val = abs(float(value))
    int_part, _, dec_part = f"{abs_val:.{decimals}f}".partition(".")
    if len(int_part) > 3:
        last3 = int_part[-3:]
        rest = int_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted_int = ",".join(groups) + "," + last3
    else:
        formatted_int = int_part
    if decimals > 0:
        return f"{sign}₹{formatted_int}.{dec_part}"
    return f"{sign}₹{formatted_int}"


def format_inr_compact(value: float, signed: bool = False) -> str:
    """Compact Indian currency formatting (Cr / L / K)."""
    sign = "−" if value < 0 else ("+" if signed and value > 0 else "")
    a = abs(float(value))
    if a >= 1e7:
        return f"{sign}₹{a / 1e7:.2f} Cr"
    if a >= 1e5:
        return f"{sign}₹{a / 1e5:.2f} L"
    if a >= 1e3:
        return f"{sign}₹{a / 1e3:.1f} K"
    return f"{sign}₹{a:.0f}"


def format_pct(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Format percentage cleanly."""
    if signed:
        return f"{value:+.{decimals}f}%"
    return f"{value:.{decimals}f}%"


def apply_plotly_theme(fig: go.Figure, height: int = 400, title: str | None = None) -> go.Figure:
    """Apply consistent, crisp typography and spacing to Plotly figures."""
    layout_kwargs = dict(
        height=height,
        template="plotly_white",
        margin=dict(l=50, r=25, t=55 if title else 35, b=45),
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        hoverlabel=dict(bgcolor="white", font_size=12),
    )
    if title:
        layout_kwargs["title"] = dict(text=title, x=0.0, xanchor="left", font=dict(size=15, color="#0F172A"))
    fig.update_layout(**layout_kwargs)
    return fig
