import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys

# Add app directory to sys.path to import ui
sys.path.append(str(Path(__file__).parent.parent))
import ui

DATA_PATH = Path(__file__).parent.parent.parent / "dataset" / "defects_use this 1120206.xlsx"

st.set_page_config(
    page_title="Defect Trends | Capstone",
    page_icon="📈",
    layout="wide",
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["created_at"]  = pd.to_datetime(df["created_at"],  errors="coerce", format="mixed")
    df["resolved_at"] = pd.to_datetime(df["resolved_at"], errors="coerce", format="mixed")
    df["module"]   = df["module"].fillna("Unknown")
    df["type"]     = df["type"].fillna("Unknown")
    df["severity"] = df["severity"].fillna("Unknown")
    df["status"]   = df["status"].fillna("Unknown")
    return df

df = load_data()

ui.render_capstone_header(
    title="Defect Trends & Velocity Analytics",
    subtitle="Time-Series Inflow, Burnup Dynamics, and Release Surge Forensics",
    badge="ANALYTICS MODULE 2",
    icon="📈",
)
ui.render_sidebar(df=df, active_page="trends")

# ── Filters Bar ───────────────────────────────────────────────────────────────
with st.container():
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        modules = ["All Modules"] + sorted(df["module"].unique().tolist())
        selected_module = st.selectbox("Filter Module", modules)
    with col2:
        types = ["All Types"] + sorted(df["type"].unique().tolist())
        selected_type = st.selectbox("Filter Type", types)
    with col3:
        severities = ["All Severities"] + ["Blocker", "Critical", "High", "Medium", "Low", "Unknown"]
        selected_severity = st.selectbox("Filter Severity", severities)
    with col4:
        freq = st.selectbox("Time Aggregation", ["Weekly (W)", "Bi-Weekly (2W)", "Monthly (M)"])

filtered = df.copy()
if selected_module != "All Modules":
    filtered = filtered[filtered["module"] == selected_module]
if selected_type != "All Types":
    filtered = filtered[filtered["type"] == selected_type]
if selected_severity != "All Severities":
    filtered = filtered[filtered["severity"] == selected_severity]

freq_code = "W" if "Weekly" in freq and "Bi" not in freq else ("2W" if "Bi-Weekly" in freq else "M")

# ── Trend Aggregations ────────────────────────────────────────────────────────
filed = filtered.dropna(subset=["created_at"])
weekly_filed = (
    filed.set_index("created_at")
    .resample(freq_code)
    .size()
    .reset_index(name="filed")
)
weekly_filed["rolling_avg"] = weekly_filed["filed"].rolling(window=3, min_periods=1).mean().round(1)

resolved = filtered.dropna(subset=["resolved_at"])
weekly_resolved = (
    resolved.set_index("resolved_at")
    .resample(freq_code)
    .size()
    .reset_index(name="resolved")
)
weekly_resolved.rename(columns={"resolved_at": "created_at"}, inplace=True)

combined = pd.merge(weekly_filed, weekly_resolved, on="created_at", how="outer").fillna(0)
combined = combined.sort_values("created_at")
combined["net_backlog_growth"] = combined["filed"] - combined["resolved"]
combined["cumulative_filed"] = combined["filed"].cumsum()
combined["cumulative_resolved"] = combined["resolved"].cumsum()

# ── Top KPIs ──────────────────────────────────────────────────────────────────
peak_week_row = combined.loc[combined["filed"].idxmax()] if len(combined) > 0 else None
peak_val = int(peak_week_row["filed"]) if peak_week_row is not None else 0
peak_date_str = peak_week_row["created_at"].strftime("%b %d, %Y") if peak_week_row is not None else "N/A"
avg_weekly_inflow = combined["filed"].mean() if len(combined) > 0 else 0
total_active = len(filtered[filtered["status"].isin({"Backlog", "Triaged", "In progress", "In Progress"})])

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        ui.render_kpi_card("Filtered Inflow", f"{len(filtered):,}", f"Scope: {selected_module}", "📥", "#2563EB"),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        ui.render_kpi_card("Peak Inflow Period", f"{peak_val} tickets", f"Week of {peak_date_str}", "🏔️", "#EA580C"),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        ui.render_kpi_card("Average Period Inflow", f"{avg_weekly_inflow:.1f} / period", "Moving run-rate", "📊", "#4F46E5"),
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        ui.render_kpi_card("Active Unresolved", f"{total_active:,}", f"Current open burden", "⏳", "#DC2626"),
        unsafe_allow_html=True,
    )

st.write("")

# ── Trend Charts ──────────────────────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    # Inflow + Rolling Average
    fig_inflow = go.Figure()
    fig_inflow.add_trace(go.Bar(
        x=combined["created_at"],
        y=combined["filed"],
        name="Tickets Filed",
        marker_color="rgba(37, 99, 235, 0.4)",
        marker_line=dict(width=1, color="#2563EB"),
    ))
    fig_inflow.add_trace(go.Scatter(
        x=combined["created_at"],
        y=combined["rolling_avg"],
        mode="lines+markers",
        name="3-Period Moving Avg",
        line=dict(color="#DC2626", width=2.5),
        marker=dict(size=4),
    ))
    ui.format_plot(fig_inflow, height=380, title="Tickets Inflow & Smoothed Moving Average")
    st.plotly_chart(fig_inflow, use_container_width=True)

with col_right:
    # Filed vs Resolved
    fig_comp = go.Figure()
    fig_comp.add_trace(go.Scatter(
        x=combined["created_at"],
        y=combined["filed"],
        mode="lines+markers",
        name="Filed (Inflow)",
        line=dict(color="#EF4444", width=2.5),
        marker=dict(size=5),
    ))
    fig_comp.add_trace(go.Scatter(
        x=combined["created_at"],
        y=combined["resolved"],
        mode="lines+markers",
        name="Resolved (Outflow)",
        line=dict(color="#10B981", width=2.5),
        marker=dict(size=5),
    ))
    ui.format_plot(fig_comp, height=380, title="Defect Intake vs. Resolution Velocity")
    st.plotly_chart(fig_comp, use_container_width=True)

# ── Net Backlog & Cumulative Burnup ───────────────────────────────────────────
st.markdown("---")
c_burn1, c_burn2 = st.columns(2)

with c_burn1:
    fig_net = px.bar(
        combined,
        x="created_at",
        y="net_backlog_growth",
        title="Net Backlog Accumulation (Filed minus Resolved)",
        color="net_backlog_growth",
        color_continuous_scale=["#10B981", "#E2E8F0", "#EF4444"],
        labels={"net_backlog_growth": "Net Growth", "created_at": "Period"},
    )
    fig_net.update_layout(coloraxis_showscale=False)
    ui.format_plot(fig_net, height=360)
    st.plotly_chart(fig_net, use_container_width=True)

with c_burn2:
    fig_cum = go.Figure()
    fig_cum.add_trace(go.Scatter(
        x=combined["created_at"],
        y=combined["cumulative_filed"],
        mode="lines",
        name="Cumulative Filed",
        line=dict(color="#3B82F6", width=2),
        fill="tozeroy",
        fillcolor="rgba(59, 130, 246, 0.08)",
    ))
    fig_cum.add_trace(go.Scatter(
        x=combined["created_at"],
        y=combined["cumulative_resolved"],
        mode="lines",
        name="Cumulative Resolved",
        line=dict(color="#10B981", width=2),
    ))
    ui.format_plot(fig_cum, height=360, title="Cumulative Inflow vs. Burnup Curve")
    st.plotly_chart(fig_cum, use_container_width=True)

# ── Velocity Diagnostic Insights ──────────────────────────────────────────────
with st.expander("📌 Release Cycle Diagnostic Notes", expanded=True):
    st.markdown(
        """
        - **August Spike (Peak of 65 Tickets):** Corresponds to User Acceptance Testing (UAT) phase and initial deployment wave.
        - **Net Inflow Deficit:** During late July and early August, intake outpaced resolution, expanding the core backlog.
        - **September Re-acceleration:** Ticket filing re-accelerated to 38 tickets/week, indicating secondary sprint testing or regression before production sign-off.
        """
    )
