"""Enterprise dark-fintech design system, UI components, and INR formatters."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

# Refined enterprise fintech palette (deep navy canvas, electric blue, emerald, amber, muted red)
PALETTE = {
    "bg_canvas": "#0B1120",
    "bg_sidebar": "#111827",
    "bg_card": "#131C31",
    "bg_card_elev": "#18233C",
    "border": "#1E2D4A",
    "border_strong": "#2C4066",
    "text_primary": "#F8FAFC",
    "text_secondary": "#CBD5E1",
    "text_muted": "#94A3B8",
    "text_dim": "#64748B",
    "night": "#3B82F6",       # Electric Blue (Night Owl / Primary)
    "treatment": "#38BDF8",   # Cyan-Blue (Free Delivery Arm)
    "control": "#64748B",     # Cool Slate (Control Arm)
    "day": "#F59E0B",         # Refined Amber (Daytime)
    "profit": "#10B981",      # Emerald Green (Profit / Positive / Pass)
    "loss": "#F43F5E",        # Muted Rose-Red (Loss / Cost / Negative)
    "fixed": "#8B5CF6",       # Muted Violet (Fixed Store Overhead)
    "grid": "#1E2D4A",
    "connector": "#334155",
}

CITY_COLORS = {
    "Bengaluru": "#10B981",
    "Mumbai": "#3B82F6",
    "Gurugram": "#F59E0B",
    "Hyderabad": "#F43F5E",
}


def inject_custom_css() -> None:
    """Inject refined enterprise dark-fintech CSS across all pages."""
    st.markdown(
        """
        <style>
        /* Layout & typography */
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 3rem;
            padding-left: 2rem;
            padding-right: 2rem;
            max-width: 1460px;
            overflow-x: hidden;
        }
        [data-testid="stColumn"] { min-width: 0; }
        html, body, [class*="css"] {
            font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
        }
        h1 {
            font-weight: 700 !important;
            letter-spacing: -0.025em !important;
            color: #F8FAFC !important;
            margin-bottom: 0.25rem !important;
            font-size: 1.85rem !important;
        }
        h2, h3 {
            font-weight: 650 !important;
            letter-spacing: -0.015em !important;
            color: #F1F5F9 !important;
        }
        p, li { color: #CBD5E1; }

        /* Sidebar polish */
        section[data-testid="stSidebar"] {
            background-color: #0F172A !important;
            border-right: 1px solid #1E2D4A !important;
        }
        section[data-testid="stSidebar"] > div {
            padding-top: 1.2rem;
        }
        .brand-box {
            padding: 0.35rem 0.1rem 0.85rem 0.1rem;
            border-bottom: 1px solid #1E2D4A;
            margin-bottom: 0.85rem;
        }
        .brand-title {
            font-size: 1.08rem;
            font-weight: 700;
            letter-spacing: -0.01em;
            color: #F8FAFC;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }
        .brand-sub {
            font-size: 0.72rem;
            color: #94A3B8;
            margin-top: 0.18rem;
            letter-spacing: 0.02em;
            text-transform: uppercase;
        }
        .sidebar-section-label {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #64748B;
            margin: 0.9rem 0 0.35rem 0;
        }
        a[data-testid="stPageLink-NavLink"] {
            border-radius: 7px !important;
            padding: 0.38rem 0.6rem !important;
            margin-bottom: 0.12rem !important;
            transition: background-color 0.15s ease;
        }
        a[data-testid="stPageLink-NavLink"]:hover {
            background-color: rgba(59, 130, 246, 0.12) !important;
        }
        a[data-testid="stPageLink-NavLink"] p {
            color: #E2E8F0 !important;
            font-size: 0.87rem !important;
            font-weight: 550 !important;
        }
        .source-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.38rem;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.28rem 0.65rem;
            border-radius: 6px;
            background: rgba(16, 185, 129, 0.12);
            border: 1px solid rgba(16, 185, 129, 0.32);
            color: #34D399;
            margin: 0.25rem 0 0.65rem 0;
        }
        .source-badge-demo {
            background: rgba(245, 158, 11, 0.12);
            border: 1px solid rgba(245, 158, 11, 0.32);
            color: #FBBF24;
        }

        /* Section headers */
        .sec-wrap {
            margin: 1.35rem 0 0.65rem 0;
            padding-bottom: 0.4rem;
            border-bottom: 1px solid #1E2D4A;
        }
        .sec-kicker {
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #3B82F6;
            margin-bottom: 0.12rem;
        }
        .sec-title {
            font-size: 1.12rem;
            font-weight: 650;
            color: #F8FAFC;
            letter-spacing: -0.01em;
            margin: 0;
        }
        .sec-sub {
            font-size: 0.82rem;
            color: #94A3B8;
            margin-top: 0.15rem;
        }

        /* KPI cards */
        .kpi-card {
            background: #131C31;
            border: 1px solid #1E2D4A;
            border-top: 3px solid #3B82F6;
            border-radius: 10px;
            padding: 1rem 1.1rem 0.92rem 1.1rem;
            height: 100%;
            margin-bottom: 0.65rem;
            transition: border-color 0.15s ease;
        }
        .kpi-card:hover { border-color: #2C4066; }
        .kpi-card-pos { border-top-color: #10B981; }
        .kpi-card-neg { border-top-color: #F43F5E; }
        .kpi-card-amber { border-top-color: #F59E0B; }
        .kpi-card-neutral { border-top-color: #64748B; }
        .kpi-top-row {
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 0.32rem;
            margin-bottom: 0.42rem;
        }
        .kpi-label {
            font-size: 0.7rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.055em;
            color: #94A3B8;
        }
        .kpi-value {
            font-size: clamp(1.18rem, 1.55vw, 1.62rem);
            font-weight: 700;
            line-height: 1.18;
            letter-spacing: -0.02em;
            color: #F8FAFC;
            font-variant-numeric: tabular-nums;
            overflow-wrap: normal;
            word-break: keep-all;
            margin-bottom: 0.28rem;
        }
        .kpi-unit {
            font-size: 0.78rem;
            font-weight: 500;
            color: #94A3B8;
            margin-left: 0.22rem;
        }
        .kpi-sub {
            font-size: 0.76rem;
            color: #94A3B8;
            line-height: 1.35;
        }
        .kpi-sub-pos { color: #34D399; font-weight: 500; }
        .kpi-sub-neg { color: #FB7185; font-weight: 500; }
        .kpi-sub-amber { color: #FBBF24; font-weight: 500; }

        /* Status pills & badges */
        .pill {
            display: inline-block;
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 0.16rem 0.46rem;
            border-radius: 4px;
            white-space: nowrap;
        }
        .pill-pos { background: rgba(16,185,129,0.16); color: #34D399; border: 1px solid rgba(16,185,129,0.3); }
        .pill-neg { background: rgba(244,63,94,0.16); color: #FB7185; border: 1px solid rgba(244,63,94,0.3); }
        .pill-blue { background: rgba(59,130,246,0.16); color: #60A5FA; border: 1px solid rgba(59,130,246,0.3); }
        .pill-amber { background: rgba(245,158,11,0.16); color: #FBBF24; border: 1px solid rgba(245,158,11,0.3); }
        .pill-muted { background: rgba(100,116,139,0.18); color: #CBD5E1; border: 1px solid rgba(100,116,139,0.32); }

        /* Executive callouts */
        .callout {
            background: #131C31;
            border: 1px solid #1E2D4A;
            border-left: 4px solid #3B82F6;
            border-radius: 8px;
            padding: 1rem 1.25rem;
            margin: 0.55rem 0 1.05rem 0;
            font-size: 0.9rem;
            line-height: 1.5;
            color: #E2E8F0;
        }
        .callout-danger { border-left-color: #F43F5E; background: rgba(244, 63, 94, 0.06); }
        .callout-success { border-left-color: #10B981; background: rgba(16, 185, 129, 0.06); }
        .callout-warning { border-left-color: #F59E0B; background: rgba(245, 158, 11, 0.06); }
        .callout-title {
            font-size: 0.96rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.25rem;
            letter-spacing: -0.01em;
        }

        /* Insight mini-cards */
        .insight-card {
            background: #131C31;
            border: 1px solid #1E2D4A;
            border-radius: 10px;
            padding: 0.95rem 1.05rem;
            height: 100%;
            margin-bottom: 0.65rem;
        }
        .insight-tag {
            font-size: 0.66rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #60A5FA;
            margin-bottom: 0.28rem;
        }
        .insight-head {
            font-size: 0.96rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 0.25rem;
        }
        .insight-body {
            font-size: 0.8rem;
            color: #94A3B8;
            line-height: 1.45;
        }

        /* Audit cards (Data Quality page) */
        .audit-card {
            background: #131C31;
            border: 1px solid #1E2D4A;
            border-radius: 10px;
            padding: 0.95rem 1.05rem;
            height: 100%;
            margin-bottom: 0.65rem;
        }
        .audit-metric {
            font-size: clamp(1.1rem, 1.35vw, 1.32rem);
            font-weight: 700;
            color: #F8FAFC;
            font-variant-numeric: tabular-nums;
            overflow-wrap: normal;
            word-break: keep-all;
            margin: 0.32rem 0 0.2rem 0;
        }

        /* Dataframe & expander polish */
        div[data-testid="stDataFrame"] {
            border: 1px solid #1E2D4A;
            border-radius: 8px;
            overflow: hidden;
        }
        div[data-testid="stExpander"] {
            background: #111827;
            border: 1px solid #1E2D4A !important;
            border-radius: 8px !important;
            margin-bottom: 0.5rem;
        }
        div[data-testid="stExpander"] summary {
            font-weight: 600;
            color: #E2E8F0 !important;
        }
        div[data-testid="stAlert"] {
            background-color: #131C31 !important;
            border: 1px solid #1E2D4A !important;
            border-radius: 8px !important;
            color: #CBD5E1 !important;
        }
        .stPlotlyChart {
            background: #131C31;
            border: 1px solid #1E2D4A;
            border-radius: 10px;
            padding: 0.45rem 0.55rem 0.2rem 0.55rem;
            margin-bottom: 0.6rem;
            overflow: hidden;
        }
        .chart-note {
            font-size: 0.76rem;
            color: #94A3B8;
            margin: -0.2rem 0 0.85rem 0.15rem;
            line-height: 1.4;
        }
        .page-kicker {
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #3B82F6;
            margin-bottom: 0.15rem;
        }
        .page-sub {
            font-size: 0.9rem;
            color: #94A3B8;
            margin-bottom: 0.95rem;
            line-height: 1.45;
        }
        @media (max-width: 900px) {
            .block-container { padding-left: 1rem; padding-right: 1rem; }
            .kpi-value { font-size: 1.38rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-kicker">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<div class="page-sub">{subtitle}</div>', unsafe_allow_html=True)


def section_header(kicker: str, title: str, subtitle: str = "") -> None:
    sub_html = f'<div class="sec-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="sec-wrap">'
        f'<div class="sec-kicker">{kicker}</div>'
        f'<div class="sec-title">{title}</div>'
        f'{sub_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def sidebar_brand() -> None:
    st.sidebar.markdown(
        '<div class="brand-box">'
        '<div class="brand-title">🦉 Zippto Night Owl</div>'
        '<div class="brand-sub">Executive Analytics · Round 2</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown('<div class="sidebar-section-label" style="margin-top:0.2rem">Navigation</div>', unsafe_allow_html=True)
    nav_items = [
        ("app.py", "Executive Overview", "📊"),
        ("pages/1_Night_Time_Economics.py", "Night-Time Economics", "🌙"),
        ("pages/2_Free_Delivery_Experiment.py", "Free Delivery Experiment", "🧪"),
        ("pages/3_Data_Quality.py", "Data Quality", "🛡️"),
        ("pages/4_Business_Questions.py", "Business Questions", "📋"),
    ]
    for path, label, icon in nav_items:
        try:
            st.sidebar.page_link(path, label=label, icon=icon)
        except Exception:
            # Bare AppTest execution of an individual subpage has no root app.py context.
            pass


def pill(label: str, tone: str = "muted") -> str:
    cls_map = {
        "pos": "pill-pos",
        "neg": "pill-neg",
        "blue": "pill-blue",
        "amber": "pill-amber",
        "muted": "pill-muted",
    }
    return f'<span class="pill {cls_map.get(tone, "pill-muted")}">{label}</span>'


def kpi_card(
    label: str,
    value: str,
    subtitle: str = "",
    tone: str = "blue",
    unit: str = "",
    badge: tuple[str, str] | None = None,
) -> str:
    """Enterprise KPI card with top status accent, tabular numerals, and optional badge."""
    card_cls = {
        "pos": "kpi-card kpi-card-pos",
        "neg": "kpi-card kpi-card-neg",
        "amber": "kpi-card kpi-card-amber",
        "neutral": "kpi-card kpi-card-neutral",
        "blue": "kpi-card",
    }.get(tone, "kpi-card")
    sub_cls = {
        "pos": "kpi-sub kpi-sub-pos",
        "neg": "kpi-sub kpi-sub-neg",
        "amber": "kpi-sub kpi-sub-amber",
    }.get(tone, "kpi-sub")
    unit_html = f'<span class="kpi-unit">{unit}</span>' if unit else ""
    badge_html = pill(badge[0], badge[1]) if badge else ""
    return (
        f'<div class="{card_cls}">'
        f'<div class="kpi-top-row"><span class="kpi-label">{label}</span>{badge_html}</div>'
        f'<div class="kpi-value">{value}{unit_html}</div>'
        f'<div class="{sub_cls}">{subtitle}</div>'
        f'</div>'
    )


def callout_card(title: str, body: str, tone: str = "info") -> str:
    cls = {
        "danger": "callout callout-danger",
        "success": "callout callout-success",
        "warning": "callout callout-warning",
    }.get(tone, "callout")
    return f'<div class="{cls}"><div class="callout-title">{title}</div><div>{body}</div></div>'


def insight_card(tag: str, headline: str, body: str) -> str:
    return (
        f'<div class="insight-card">'
        f'<div class="insight-tag">{tag}</div>'
        f'<div class="insight-head">{headline}</div>'
        f'<div class="insight-body">{body}</div>'
        f'</div>'
    )


def audit_card(title: str, status_label: str, metric: str, detail: str, tone: str = "pos") -> str:
    return (
        f'<div class="audit-card">'
        f'<div class="kpi-top-row"><span class="kpi-label">{title}</span>{pill(status_label, tone)}</div>'
        f'<div class="audit-metric">{metric}</div>'
        f'<div class="kpi-sub">{detail}</div>'
        f'</div>'
    )


def format_inr(value: float, decimals: int = 2, signed: bool = False) -> str:
    """Format a number in Indian Rupee notation (e.g., ₹20,60,800.00)."""
    sign = "−" if value < 0 else ("+" if signed and value > 0 else "")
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
    return f"{sign}₹{formatted_int}.{dec_part}" if decimals > 0 else f"{sign}₹{formatted_int}"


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
    return f"{value:+.{decimals}f}%" if signed else f"{value:.{decimals}f}%"


def apply_plotly_theme(
    fig: go.Figure,
    height: int = 400,
    title: str | None = None,
    subtitle: str | None = None,
) -> go.Figure:
    """Apply cohesive dark-navy enterprise Plotly styling with generous anti-overlap margins."""
    title_html = None
    if title:
        if subtitle:
            title_html = (
                f"{title}<br>"
                f"<span style='font-size:11.5px;color:#94A3B8;font-weight:400'>{subtitle}</span>"
            )
        else:
            title_html = title

    top_margin = 84 if (title and subtitle) else (58 if title else 36)
    layout_kwargs = dict(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=52, r=24, t=top_margin, b=66),
        font=dict(
            family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
            size=12,
            color="#CBD5E1",
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.18,
            xanchor="center",
            x=0.5,
            bgcolor="rgba(0,0,0,0)",
            font=dict(size=11, color="#CBD5E1"),
        ),
        hoverlabel=dict(
            bgcolor="#0F172A",
            bordercolor="#334155",
            font=dict(size=12, color="#F8FAFC", family="Inter, Segoe UI, sans-serif"),
        ),
    )
    if title_html:
        layout_kwargs["title"] = dict(
            text=title_html,
            x=0.01,
            xanchor="left",
            y=0.96,
            yanchor="top",
            font=dict(size=14.5, color="#F8FAFC"),
        )
    fig.update_layout(**layout_kwargs)
    fig.update_xaxes(
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["connector"],
        linecolor=PALETTE["border_strong"],
        tickfont=dict(color="#94A3B8", size=11),
        title_font=dict(color="#CBD5E1", size=11.5),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor=PALETTE["grid"],
        zerolinecolor=PALETTE["connector"],
        linecolor=PALETTE["border_strong"],
        tickfont=dict(color="#94A3B8", size=11),
        title_font=dict(color="#CBD5E1", size=11.5),
        automargin=True,
    )
    return fig
