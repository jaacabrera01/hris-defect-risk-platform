"""
UI and Styling module for the HRIS Defect Dashboard (MBAN Capstone).
Implements the Agroxa Material Design Admin Dashboard Theme:
- Roboto typography & Material Design elevation
- Agroxa color palette (Primary Blue #1B82EC, Coral Danger #F16C69, Jade Success #35A989, Amber Warning #F5B225)
- Iconic Agroxa colored mini-stat cards with vertical watermark labels (.verti-label) and backdrop icons
- Agroxa Topbar banner and Page-Title-Box with breadcrumbs and state-information tags
- Agroxa Nav-Pills segmented navigation tabs
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from pathlib import Path
import pandas as pd

# ── Agroxa Color Palettes ──────────────────────────────────────────────────────
# Agroxa Core Colors:
# Primary: #1B82EC (Electric Blue)
# Danger:  #F16C69 (Coral Red)
# Success: #35A989 (Teal / Jade Green)
# Warning: #F5B225 (Warm Amber)
# Info:    #29BBE3 (Cyan Blue)
# Dark:    #2F3640 (Deep Navy / Charcoal)
# Light:   #F4F5F8 (Canvas Background)

SEV_COLORS = {
    "Critical": "#F16C69",  # Agroxa Danger (Coral Red)
    "Major": "#F5B225",     # Agroxa Warning (Amber)
    "Minor": "#1B82EC",     # Agroxa Primary (Electric Blue)
    "Trivial": "#35A989",   # Agroxa Success (Jade Green)
    "Blocker": "#F16C69",   # Legacy alias
    "High": "#F5B225",      # Legacy alias
    "Medium": "#1B82EC",    # Legacy alias
    "Low": "#35A989",       # Legacy alias
    "Unknown": "#98A6AD",   # Agroxa Muted Slate
}

SEV_BG_COLORS = {
    "Critical": "#FEECEB",
    "Major": "#FEF7E9",
    "Minor": "#E8F2FD",
    "Trivial": "#EBF6F3",
    "Blocker": "#FEECEB",
    "High": "#FEF7E9",
    "Medium": "#E8F2FD",
    "Low": "#EBF6F3",
    "Unknown": "#F2F4F7",
}

STATUS_COLORS = {
    "Verified": "#35A989",
    "New": "#F5B225",
    "Wontfix": "#98A6AD",
    "Done": "#29BBE3",
    "In Progress": "#1B82EC",
    "In progress": "#1B82EC",
    "Triaged": "#7C3AED",
    "Backlog": "#F16C69",
    "Deferred": "#98A6AD",
    "Unknown": "#CED4DA",
}

AGROXA_CHART_COLORS = ["#1B82EC", "#F16C69", "#35A989", "#F5B225", "#29BBE3", "#7C3AED", "#98A6AD"]


def apply_theme():
    """Injects Agroxa Material Design CSS styles into the Streamlit app."""
    st.markdown(
        """
        <style>
        /* ── Agroxa Typography (Roboto Google Font) ── */
        @import url('https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Roboto', -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif !important;
            color: #323A46;
        }

        /* ── HIDE STREAMLIT UI CHROME (Header, Deploy button, Footer, Toolbar) ── */
        #MainMenu { visibility: hidden !important; }
        header[data-testid="stHeader"] { display: none !important; }
        footer { visibility: hidden !important; }
        div[data-testid="stToolbar"] { display: none !important; }
        div[data-testid="stDecoration"] { display: none !important; }
        div[data-testid="stStatusWidget"] { display: none !important; }

        /* ── MAIN CONTENT CONTAINER (Agroxa Canvas #F4F5F8) ── */
        .stApp {
            background-color: #F4F5F8 !important;
        }

        div.block-container {
            padding-top: 1rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1440px;
        }

        /* ── AGROXA VERTICAL WHITE SIDEBAR (themesbrand.com/agroxa/layouts/index.html) ── */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF !important;
            border-right: 1px solid #E9ECEF !important;
            width: 250px !important;
            min-width: 250px !important;
            display: block !important;
            visibility: visible !important;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.04) !important;
        }

        section[data-testid="stSidebar"] div.block-container {
            padding: 0.85rem 0.85rem !important;
            color: #495057 !important;
        }

        /* Hide Streamlit default pages nav list */
        div[data-testid="stSidebarNav"] {
            display: none !important;
        }

        /* Agroxa Metismenu Title (.menu-title) */
        .agroxa-menu-title {
            padding: 12px 14px 6px 14px !important;
            letter-spacing: 1.2px !important;
            pointer-events: none !important;
            cursor: default !important;
            font-size: 11px !important;
            text-transform: uppercase !important;
            color: #70767B !important;
            font-weight: 600 !important;
        }

        /* Sidebar radio navigation options styled as Agroxa Metismenu */
        section[data-testid="stSidebar"] [data-testid="stRadio"] > div {
            gap: 2px;
        }

        section[data-testid="stSidebar"] [data-testid="stRadio"] label {
            background-color: transparent !important;
            padding: 10px 14px !important;
            border-radius: 4px !important;
            color: #545A6D !important;
            font-size: 0.88rem !important;
            font-weight: 500 !important;
            transition: all 0.2s ease !important;
            cursor: pointer !important;
            margin-bottom: 2px !important;
            border: 1px solid transparent !important;
            display: flex !important;
            align-items: center !important;
        }

        section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
            color: #1B82EC !important;
            background-color: #F8F9FA !important;
        }

        section[data-testid="stSidebar"] [data-testid="stRadio"] label[data-checked="true"],
        section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
            background-color: #F0F6FD !important;
            color: #1B82EC !important;
            font-weight: 600 !important;
            border-left: 3px solid #1B82EC !important;
            border-radius: 0 4px 4px 0 !important;
        }

        /* Hide native radio circles */
        section[data-testid="stSidebar"] [data-testid="stRadio"] input {
            display: none !important;
        }

        section[data-testid="stSidebar"] [data-testid="stRadio"] div[data-testid="stMarkdownContainer"] p {
            color: inherit !important;
            font-size: 0.88rem !important;
            font-weight: inherit !important;
            margin: 0 !important;
        }

        /* Agroxa Vertical User Details Block (.user-details) */
        .agroxa-user-details {
            padding: 12px 10px;
            background: #F8F9FA;
            border: 1px solid #E9ECEF;
            border-radius: 6px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .agroxa-user-avatar {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            background: #1B82EC;
            color: #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.05rem;
            font-weight: 700;
            box-shadow: 0 2px 4px rgba(27, 130, 236, 0.25);
            flex-shrink: 0;
        }

        .agroxa-user-info {
            overflow: hidden;
        }

        .agroxa-user-name {
            font-size: 0.88rem;
            font-weight: 600;
            color: #323A46;
            line-height: 1.2;
            white-space: nowrap;
            text-overflow: ellipsis;
            overflow: hidden;
        }

        .agroxa-user-role {
            font-size: 0.72rem;
            color: #70767B;
            margin-top: 2px;
        }

        /* ── AGROXA TOPBAR ── */
        .agroxa-topbar {
            background: #1B82EC;
            color: #FFFFFF;
            padding: 12px 24px;
            border-radius: 6px;
            margin-bottom: 14px;
            box-shadow: 0 2px 8px rgba(27, 130, 236, 0.35);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }

        .agroxa-brand {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .agroxa-logo-text {
            font-size: 1.35rem;
            font-weight: 700;
            letter-spacing: 0.5px;
            color: #FFFFFF;
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .agroxa-badge-tag {
            background: rgba(255, 255, 255, 0.22);
            color: #FFFFFF;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }

        .agroxa-topbar-right {
            display: flex;
            align-items: center;
            gap: 16px;
        }

        .agroxa-search-pill {
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.3);
            border-radius: 30px;
            padding: 5px 14px;
            color: #FFFFFF;
            font-size: 0.82rem;
            display: flex;
            align-items: center;
            gap: 6px;
        }

        /* ── AGROXA PAGE TITLE BOX & BREADCRUMBS ── */
        .agroxa-page-title-box {
            background: #FFFFFF;
            border: 1px solid #E9ECEF;
            border-radius: 4px;
            padding: 14px 20px;
            margin-bottom: 18px;
            box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.44);
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }

        .agroxa-page-title {
            font-size: 1.15rem;
            font-weight: 600;
            color: #323A46;
            margin: 0;
            line-height: 1.3;
        }

        .agroxa-breadcrumb {
            font-size: 0.8rem;
            color: #98A6AD;
            margin-top: 2px;
        }

        .agroxa-breadcrumb span {
            color: #1B82EC;
            font-weight: 500;
        }

        .agroxa-state-info {
            display: flex;
            align-items: center;
            gap: 16px;
            flex-wrap: wrap;
        }

        .agroxa-state-item {
            text-align: right;
            border-left: 1px solid #E9ECEF;
            padding-left: 14px;
        }

        .agroxa-state-label {
            font-size: 0.72rem;
            color: #98A6AD;
            text-transform: uppercase;
            font-weight: 600;
        }

        .agroxa-state-value {
            font-size: 0.95rem;
            font-weight: 700;
            color: #323A46;
        }

        /* ── AGROXA MINI-STAT CARD (.mini-stat) ── */
        .mini-stat {
            position: relative;
            overflow: hidden;
            border-radius: 4px;
            box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.55);
            padding: 18px 20px;
            margin-bottom: 16px;
            height: 100%;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            color: #FFFFFF;
        }

        .mini-stat:hover {
            transform: translateY(-3px);
            box-shadow: 0 6px 18px 0 rgba(0, 0, 0, 0.12);
        }

        /* Rotated Vertical Watermark Label (Agroxa Signature) */
        .mini-stat .verti-label {
            -webkit-transform: rotate(-90deg);
            transform: rotate(-90deg);
            position: absolute;
            top: 50px;
            right: -10px;
            letter-spacing: 2px;
            font-size: 0.78rem;
            font-weight: 700;
            color: rgba(255, 255, 255, 0.38);
            text-transform: uppercase;
            pointer-events: none;
        }

        /* Large Background Watermark Icon (Agroxa Signature) */
        .mini-stat .mini-stat-icon {
            position: absolute;
            right: 28px;
            top: -12px;
            font-size: 4.8rem;
            color: rgba(255, 255, 255, 0.22);
            line-height: 1;
            pointer-events: none;
        }

        .mini-stat-title {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            color: rgba(255, 255, 255, 0.85);
            margin-bottom: 6px;
        }

        .mini-stat-value {
            font-size: 1.85rem;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.15;
            margin-bottom: 8px;
        }

        .mini-stat-sub {
            display: flex;
            align-items: center;
            font-size: 0.78rem;
            color: rgba(255, 255, 255, 0.9);
        }

        .mini-stat-badge {
            background: rgba(255, 255, 255, 0.95);
            border-radius: 4px;
            padding: 2px 7px;
            font-size: 0.72rem;
            font-weight: 700;
            margin-right: 6px;
        }

        /* ── AGROXA CONTENT CONTAINER CARD ── */
        .content-card, .card {
            background: #FFFFFF;
            border: 1px solid #E9ECEF;
            border-radius: 4px;
            padding: 20px;
            box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.44);
            margin-bottom: 18px;
        }

        .card-title {
            font-size: 0.95rem;
            font-weight: 600;
            color: #323A46;
            margin-bottom: 14px;
            text-transform: none;
            letter-spacing: 0.2px;
        }

        /* ── AGROXA PILL BADGES ── */
        .pill-badge {
            display: inline-flex;
            align-items: center;
            padding: 3px 9px;
            border-radius: 30px;
            font-size: 0.74rem;
            font-weight: 600;
            line-height: 1.25;
            margin-right: 4px;
        }

        /* ── AGROXA SEGMENTED TABS (Nav-Pills Style) ── */
        div[data-baseweb="tab-list"] {
            gap: 6px;
            background-color: #FFFFFF;
            padding: 6px;
            border-radius: 30px;
            margin-bottom: 18px;
            border: 1px solid #E9ECEF;
            box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
        }

        button[data-baseweb="tab"] {
            border-radius: 24px !important;
            padding: 8px 18px !important;
            font-weight: 500 !important;
            font-size: 0.88rem !important;
            color: #495057 !important;
            background-color: transparent !important;
            border: none !important;
            transition: all 0.2s ease !important;
        }

        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: #1B82EC !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(27, 130, 236, 0.35) !important;
        }

        button[data-baseweb="tab"]:hover {
            color: #1B82EC !important;
        }

        /* ── RESPONSIVE DATAFRAME POLISH ── */
        div[data-testid="stDataFrame"] {
            border-radius: 4px;
            overflow: hidden;
            border: 1px solid #E9ECEF;
            box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.35);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_capstone_header(title: str, subtitle: str, badge: str = "MBAN 700 CAPSTONE", icon: str = "🐞"):
    """Renders the signature Agroxa Topbar banner with brand identity and metadata."""
    apply_theme()
    st.markdown(
        f"""
        <div class="agroxa-topbar">
            <div class="agroxa-brand">
                <span class="agroxa-logo-text">
                    <span>{icon} {title}</span>
                </span>
                <span class="agroxa-badge-tag">{badge}</span>
            </div>
            <div class="agroxa-topbar-right">
                <div class="agroxa-search-pill">
                    <span>🔍</span>
                    <span>Intelligent Quality Analytics</span>
                </div>
                <div style="font-size: 0.8rem; background: rgba(0,0,0,0.15); padding: 4px 10px; border-radius: 20px; color: #FFF;">
                    Mapúa University · 2026
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dataset_meta_strip(df):
    """Renders the Agroxa Page-Title-Box with breadcrumbs and live state information."""
    total_tickets = len(df)
    total_bugs = len(df[df["type"] == "Bug"])
    if "is_resolved" in df.columns:
        open_count = int((df["is_resolved"] == 0).sum())
    else:
        open_count = int(df["status"].isin({"New", "Wontfix", "Backlog", "Triaged", "In progress", "In Progress"}).sum())
    if "is_high_risk" in df.columns:
        high_risk = int(((df["type"] == "Bug") & (df["is_high_risk"] == 1)).sum())
    else:
        high_risk = int(((df["type"] == "Bug") & (df["severity"].isin(["Blocker", "Critical"]))).sum())
    modules_count = df["module"].nunique()

    st.markdown(
        f"""
        <div class="agroxa-page-title-box">
            <div>
                <h4 class="agroxa-page-title">HRIS Defect Intelligence Dashboard</h4>
                <div class="agroxa-breadcrumb">
                    Home / <span>MBAN Capstone</span> / Defect Quality Analytics / Enterprise Release Gate
                </div>
            </div>
            <div class="agroxa-state-info">
                <div class="agroxa-state-item">
                    <div class="agroxa-state-label">Catalog Total</div>
                    <div class="agroxa-state-value">{total_tickets:,} Tickets</div>
                </div>
                <div class="agroxa-state-item">
                    <div class="agroxa-state-label">Defect Bugs</div>
                    <div class="agroxa-state-value" style="color: #1B82EC;">{total_bugs:,}</div>
                </div>
                <div class="agroxa-state-item">
                    <div class="agroxa-state-label">High-Risk (P1/P2)</div>
                    <div class="agroxa-state-value" style="color: #F16C69;">{high_risk}</div>
                </div>
                <div class="agroxa-state-item">
                    <div class="agroxa-state-label">Active Backlog</div>
                    <div class="agroxa-state-value" style="color: #F5B225;">{open_count}</div>
                </div>
                <div class="agroxa-state-item">
                    <div class="agroxa-state-label">Subsystems</div>
                    <div class="agroxa-state-value">{modules_count} Modules</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(title: str, value: str, subtext: str = "", icon: str = "📌", accent_color: str = "#1B82EC"):
    """
    Renders an authentic Agroxa signature mini-stat card (.mini-stat)
    complete with rotated vertical label (.verti-label) and backdrop watermark icon.
    """
    # Color mapping to Agroxa theme backgrounds
    bg_style = f"background: {accent_color};"
    text_color = accent_color if accent_color in ["#1B82EC", "#F16C69", "#35A989", "#F5B225", "#29BBE3"] else "#1B82EC"

    # Derive short uppercase watermark word for vertical label
    verti_word = title.split()[0].upper()

    return f"""
    <div class="mini-stat" style="{bg_style}">
        <div class="verti-label">{verti_word}</div>
        <div class="mini-stat-icon">{icon}</div>
        <div class="mini-stat-title">{title}</div>
        <div class="mini-stat-value">{value}</div>
        <div class="mini-stat-sub">
            <span class="mini-stat-badge" style="color: {text_color};">● Active</span>
            <span>{subtext}</span>
        </div>
    </div>
    """


def format_plot(fig, height=380, title=None):
    """
    Applies the Agroxa Material Design aesthetic to Plotly figures:
    - Roboto typography
    - Soft grey gridlines (#E9ECEF)
    - Transparent canvas backgrounds
    - Agroxa high-contrast dark hover tooltips (#2F3640)
    """
    layout_kwargs = dict(
        height=height,
        font=dict(family="Roboto, sans-serif", color="#323A46", size=12),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=16, r=16, t=44 if title else 20, b=20),
        xaxis=dict(
            showgrid=True,
            gridcolor="#E9ECEF",
            zeroline=False,
            linecolor="#CED4DA",
            tickfont=dict(size=11, color="#707070", family="Roboto, sans-serif"),
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor="#E9ECEF",
            zeroline=False,
            linecolor="#CED4DA",
            tickfont=dict(size=11, color="#707070", family="Roboto, sans-serif"),
        ),
        legend=dict(
            font=dict(size=11, color="#323A46", family="Roboto, sans-serif"),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="#E9ECEF",
            borderwidth=1,
        ),
        hoverlabel=dict(
            bgcolor="#2F3640",
            font_size=12,
            font_family="Roboto, sans-serif",
            font_color="#FFFFFF",
        ),
    )
    if title:
        layout_kwargs["title"] = dict(
            text=f"<b>{title}</b>",
            font=dict(size=14, color="#323A46", family="Roboto, sans-serif"),
            x=0.0,
            xanchor="left",
        )
    fig.update_layout(**layout_kwargs)
    return fig


def get_severity_badge_html(severity: str) -> str:
    """Returns styled HTML badge for a severity string using Agroxa color tokens."""
    color = SEV_COLORS.get(severity, "#98A6AD")
    bg = SEV_BG_COLORS.get(severity, "#F2F4F7")
    return f'<span class="pill-badge" style="background-color: {bg}; color: {color}; border: 1px solid {color}33;">{severity}</span>'


def render_agroxa_sidebar(df=None, active_page=None):
    """
    Renders the authentic Agroxa Vertical Layout Sidebar (themesbrand.com/agroxa/layouts/index.html):
    - Dark vertical menu (#2B3A4A)
    - User details avatar block (.user-details)
    - Metismenu category section titles (.menu-title)
    - Active nav pill items with Agroxa primary accent (#1B82EC)
    - Metric summary footer
    """
    with st.sidebar:
        # 1. Top Brand / App Title
        st.markdown(
            """
            <div style="padding: 10px 4px 14px 4px; border-bottom: 1px solid #E9ECEF; margin-bottom: 12px;">
                <div style="font-size: 1.15rem; font-weight: 700; color: #1B82EC; display: flex; align-items: center; gap: 8px;">
                    <span style="font-size: 1.35rem;">🐞</span>
                    <span style="letter-spacing: 0.5px; color: #323A46;">DEFECT <span style="color: #1B82EC;">INTEL</span></span>
                </div>
                <div style="font-size: 0.72rem; color: #70767B; text-transform: uppercase; letter-spacing: 0.6px; margin-top: 3px;">
                    MBAN 700 · Mapúa University
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 2. Agroxa Signature .user-details block
        st.markdown(
            """
            <div class="agroxa-user-details">
                <div class="agroxa-user-avatar">JC</div>
                <div class="agroxa-user-info">
                    <div class="agroxa-user-name">Juliana Cabrera</div>
                    <div class="agroxa-user-role">Lead QA / Researcher</div>
                </div>
            </div>
            <div class="agroxa-menu-title">Main Navigation</div>
            """,
            unsafe_allow_html=True,
        )

        menu_options = [
            "📊 Executive Overview",
            "🔥 Module Heatmap",
            "📈 Defect Trends",
            "🤖 ML Risk Scores",
            "💰 Cost Estimator",
            "📋 Findings & Roadmap",
            "⚡ Triage & Inspection",
        ]

        default_idx = 0
        if active_page and active_page in menu_options:
            default_idx = menu_options.index(active_page)

        selected = st.radio(
            "Navigation Menu",
            menu_options,
            index=default_idx,
            label_visibility="collapsed",
            key="agroxa_vertical_menu_nav",
        )

        total_tickets = len(df) if df is not None else 0
        if df is not None and "is_resolved" in df.columns:
            open_count = int((df["is_resolved"] == 0).sum())
            resolved_count = int((df["is_resolved"] == 1).sum())
        elif df is not None:
            open_count = int(df["status"].isin({"New", "Wontfix", "Backlog", "Triaged", "In progress", "In Progress"}).sum())
            resolved_count = total_tickets - open_count
        else:
            open_count, resolved_count = 0, 0
        if df is not None and "is_high_risk" in df.columns:
            high_risk = int(((df["type"] == "Bug") & (df["is_high_risk"] == 1)).sum())
        elif df is not None:
            high_risk = int(((df["type"] == "Bug") & (df["severity"].isin(["Blocker", "Critical"]))).sum())
        else:
            high_risk = 0
        res_rate = (resolved_count / total_tickets * 100) if total_tickets > 0 else 0.0

        st.markdown(
            f"""
            <div class="agroxa-menu-title" style="margin-top: 18px;">Catalog Status</div>
            <div style="padding: 12px 14px; background: #F8F9FA; border: 1px solid #E9ECEF; border-radius: 4px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size: 0.78rem;">
                    <span style="color:#70767B;">Catalog Total:</span>
                    <b style="color:#323A46;">{total_tickets:,} Tickets</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size: 0.78rem;">
                    <span style="color:#70767B;">High-Risk (P1/P2):</span>
                    <b style="color:#F16C69;">{high_risk} High Risk</b>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:6px; font-size: 0.78rem;">
                    <span style="color:#70767B;">Active Backlog:</span>
                    <b style="color:#F5B225;">{open_count} Open</b>
                </div>
                <div style="display:flex; justify-content:space-between; font-size: 0.78rem;">
                    <span style="color:#70767B;">Resolution Rate:</span>
                    <b style="color:#35A989;">{res_rate:.1f}%</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        return selected


def render_sidebar(df=None, active_page=""):
    """Graceful sidebar handler for legacy pages."""
    return render_agroxa_sidebar(df, active_page)
