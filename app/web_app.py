import streamlit as st
import pandas as pd
from pathlib import Path
import sys

# Ensure parent and tab paths are importable
current_dir = Path(__file__).resolve().parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

# Import individual tab modules
from tabs import (
    tab1_overview,
    tab2_hotspots,
    tab3_trends,
    tab4_predictor,
    tab5_copq,
    tab6_release_gate,
    tab7_about,
)

# -----------------------------------------------------------------------------
# 1. Page Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="HRIS Defect Intelligence | MBAN 700",
    page_icon="🐞",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# -----------------------------------------------------------------------------
# 2. Load Global CSS Stylesheet (Adapted from jaacabrera01/mban626_jac)
# -----------------------------------------------------------------------------
css_file = current_dir / "styles.css"
if css_file.exists():
    with open(css_file, "r") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 3. Cached Data Loader (1,254 Tickets across 14 Modules)
# -----------------------------------------------------------------------------
@st.cache_data
def load_defect_data():
    candidate_paths = [
        current_dir.parent / "dataset" / "defects_use this 1120206.xlsx",
        current_dir.parent / "defects_28112026_clean.csv",
        current_dir.parent / "data" / "defects_28112026_clean.csv",
        current_dir.parent / "defects_28112026_clean.xlsx",
        current_dir.parent / "data" / "defects.xlsx",
    ]
    for p in candidate_paths:
        if p.exists():
            if p.suffix == ".csv":
                df = pd.read_csv(p)
            else:
                df = pd.read_excel(p)
            # Ensure standard column types
            for col in ["module", "submodule", "severity", "priority", "status", "type"]:
                if col in df.columns:
                    df[col] = df[col].fillna("Unknown").astype(str)
            if "resolution_days" in df.columns:
                df["resolution_days"] = pd.to_numeric(df["resolution_days"], errors="coerce")
            if "is_resolved" in df.columns:
                df["is_resolved"] = pd.to_numeric(df["is_resolved"], errors="coerce").fillna(0).astype(int)
            return df

    # Fallback synthetic frame if data file is missing
    st.warning("⚠️ Cleaned defect dataset not found. Loading fallback records.")
    return pd.DataFrame({
        "ticket_id": [f"DEF-{i:04d}" for i in range(1, 101)],
        "type": ["Bug"] * 90 + ["Idea"] * 6 + ["Question"] * 4,
        "module": ["Payroll"] * 30 + ["Attendance"] * 30 + ["Employees"] * 40,
        "severity": ["Critical"] * 20 + ["Major"] * 50 + ["Minor"] * 30,
        "priority": ["High"] * 30 + ["Medium"] * 50 + ["Low"] * 20,
        "status": ["Resolved"] * 85 + ["Backlog"] * 15,
        "resolution_days": [3.5] * 100,
    })

df = load_defect_data()

# -----------------------------------------------------------------------------
# 4. Superset Native Filter Bar (Left Collapsible Drawer)
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown(
        """
        <div class="superset-filter-header">
            <span>⚡ Native Filter Bar</span>
            <span class="superset-pill pill-info">Superset UI</span>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.caption("Apply global scoping across all dashboard tabs, KPI cards, and charts.")

    # Reset filter state button
    if st.button("🔄 Clear All Filters", use_container_width=True):
        st.session_state["filter_mod"] = "All Modules"
        st.session_state["filter_sev"] = []
        st.session_state["filter_type"] = "All Types"
        st.rerun()

    # Module filter
    all_mods = ["All Modules"] + sorted(df["module"].dropna().unique().tolist()) if "module" in df.columns else ["All Modules"]
    sel_mod = st.selectbox("Module Scope", all_mods, key="filter_mod")

    # Severity filter
    sev_options = [s for s in ["Critical", "Major", "Minor", "Trivial"] if "severity" in df.columns and s in df["severity"].unique()]
    if not sev_options:
        sev_options = ["Critical", "Major", "Minor", "Trivial"]
    sel_sev = st.multiselect("Severity Tier", sev_options, key="filter_sev")

    # Issue Type filter
    type_options = ["All Types"] + sorted(df["type"].dropna().unique().tolist()) if "type" in df.columns else ["All Types"]
    sel_type = st.selectbox("Issue Classification", type_options, key="filter_type")

    st.markdown("---")
    st.markdown(
        "<div style='font-size:0.72rem; color:#718096; line-height:1.4;'>"
        "<b>Dashboard Standard:</b> Apache Superset Design Language with Ant Design elevation tokens."
        "</div>",
        unsafe_allow_html=True
    )

# Apply global scoping
df_scoped = df.copy()
active_filter_tags = []
if sel_mod != "All Modules" and "module" in df_scoped.columns:
    df_scoped = df_scoped[df_scoped["module"] == sel_mod]
    active_filter_tags.append(f"Module: {sel_mod}")
if len(sel_sev) > 0 and "severity" in df_scoped.columns:
    df_scoped = df_scoped[df_scoped["severity"].isin(sel_sev)]
    active_filter_tags.append(f"Severity: {', '.join(sel_sev)}")
if sel_type != "All Types" and "type" in df_scoped.columns:
    df_scoped = df_scoped[df_scoped["type"] == sel_type]
    active_filter_tags.append(f"Type: {sel_type}")

# -----------------------------------------------------------------------------
# 5. App Header & Title Banner (Fits Exactly in Viewport)
# -----------------------------------------------------------------------------
st.markdown(
    "<h1 style='margin:0; padding:0; font-size:1.20rem; width:100%; max-width:100%; height:44px; display:flex; align-items:center; line-height:44px;'>Enterprise HRIS Defect Prevention & Risk Platform</h1>",
    unsafe_allow_html=True
)

# -----------------------------------------------------------------------------
# 6. Segmented Button-Tab Navigation (Replicated from jaacabrera01/mban626_jac)
# -----------------------------------------------------------------------------
tab_names = [
    "📊 Executive Overview",
    "🔥 Module Hotspots & EDA",
    "📈 Defect Trends & Cycle Time",
    "🤖 ML Risk Predictor",
    "💰 CoPQ & Knapsack Optimizer",
    "🛡️ Release Gate & SHAP Audit",
    "📚 About & Methodology",
]

# Read active_tab from query params for state persistence across browser refresh
query_params = st.query_params
if "active_tab" in query_params:
    try:
        param_val = int(query_params["active_tab"])
        if 0 <= param_val < len(tab_names):
            st.session_state.active_tab = param_val
        else:
            st.session_state.active_tab = 0
    except (ValueError, TypeError):
        st.session_state.active_tab = 0
elif "active_tab" not in st.session_state:
    st.session_state.active_tab = 0

# Render horizontal navigation buttons
tab_cols = st.columns(len(tab_names))
for idx, (col, name) in enumerate(zip(tab_cols, tab_names)):
    button_type = "primary" if st.session_state.active_tab == idx else "secondary"
    if col.button(name, key=f"tab_nav_{idx}", use_container_width=True, type=button_type):
        st.session_state.active_tab = idx
        st.query_params["active_tab"] = str(idx)
        st.rerun()

st.query_params["active_tab"] = str(st.session_state.active_tab)

# Active Scope Indicator Banner (Only shown when filters are actively applied)
if active_filter_tags:
    st.markdown(
        f"<div class='superset-scope-banner' style='padding:4px 10px; margin-bottom:4px; font-size:0.72rem;'>"
        f"<span>⚡ <b>Active Scope:</b> {' · '.join(active_filter_tags)}</span>"
        f"<span class='superset-pill pill-warning'>{len(df_scoped):,} of {len(df):,} Sliced Tickets</span>"
        f"</div>",
        unsafe_allow_html=True
    )
    st.markdown("<hr style='margin-top: 2px; margin-bottom: 4px; border-color: #E2E8F0;'>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 7. Dispatch Active Tab Module
# -----------------------------------------------------------------------------
active_tab = st.session_state.active_tab

tab_dispatchers = {
    0: tab1_overview.render,
    1: tab2_hotspots.render,
    2: tab3_trends.render,
    3: tab4_predictor.render,
    4: tab5_copq.render,
    5: tab6_release_gate.render,
    6: tab7_about.render,
}

render_func = tab_dispatchers.get(active_tab, tab1_overview.render)
render_func(df_scoped)

# Compact Footer
st.markdown(
    "<div style='text-align: center; margin-top: 8px; font-size: 0.70rem; color: #64748B;'>"
    "© 2026 Mapúa University · Juliana Amparo Cabrera"
    "</div>",
    unsafe_allow_html=True
)
