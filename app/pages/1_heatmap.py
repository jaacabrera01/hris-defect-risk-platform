import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
import sys

# Add app directory to sys.path to import ui
sys.path.append(str(Path(__file__).parent.parent))
import ui

DATA_PATH = Path(__file__).parent.parent.parent / "dataset" / "defects_use this 1120206.xlsx"

st.set_page_config(
    page_title="Defect Heatmap | Capstone",
    page_icon="🔥",
    layout="wide",
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["severity"] = df["severity"].fillna("Unknown")
    df["module"] = df["module"].fillna("Unknown")
    df["status"] = df["status"].fillna("Unknown")
    df["type"] = df["type"].fillna("Unknown")
    df["root_cause"] = df["root_cause"].fillna("Unknown")
    return df

df = load_data()

ui.render_capstone_header(
    title="Module & Root Cause Defect Heatmap",
    subtitle="Bivariate Density Mapping of Severity Concentration Across HRIS Subsystems",
    badge="ANALYTICS MODULE 1",
    icon="🔥",
)
ui.render_sidebar(df=df, active_page="heatmap")

SEV_ORDER = ["Blocker", "Critical", "High", "Medium", "Low", "Unknown"]

# ── Control Filter Bar ────────────────────────────────────────────────────────
with st.container():
    c_view, c_stat, c_metric = st.columns([2, 3, 2])
    with c_view:
        view = st.radio(
            "Heatmap Dimension",
            ["Module × Severity", "Root Cause × Severity"],
            horizontal=True,
        )
    with c_stat:
        all_statuses = sorted(df["status"].unique().tolist())
        selected_statuses = st.multiselect(
            "Filter by Ticket Status",
            all_statuses,
            default=all_statuses,
        )
    with c_metric:
        norm_mode = st.selectbox(
            "Display Metric",
            ["Absolute Bug Count", "Row Percentage (%)", "Column Percentage (%)"],
        )

bugs = df[(df["type"] == "Bug") & (df["status"].isin(selected_statuses))]

# ── Top KPIs ──────────────────────────────────────────────────────────────────
top_kpi1, top_kpi2, top_kpi3, top_kpi4 = st.columns(4)
total_filtered_bugs = len(bugs)
blockers_count = len(bugs[bugs["severity"] == "Blocker"])
critical_count = len(bugs[bugs["severity"] == "Critical"])
top_cluster = bugs["module"].value_counts().index[0] if len(bugs) > 0 else "N/A"

with top_kpi1:
    st.markdown(
        ui.render_kpi_card("Filtered Bugs", f"{total_filtered_bugs:,}", f"From {len(df)} total tickets", "🐞", "#2563EB"),
        unsafe_allow_html=True,
    )
with top_kpi2:
    st.markdown(
        ui.render_kpi_card("Blockers", f"{blockers_count:,}", f"{(blockers_count/max(total_filtered_bugs,1)*100):.1f}% of filtered bugs", "🛑", "#DC2626"),
        unsafe_allow_html=True,
    )
with top_kpi3:
    st.markdown(
        ui.render_kpi_card("Criticals", f"{critical_count:,}", f"{(critical_count/max(total_filtered_bugs,1)*100):.1f}% of filtered bugs", "⚠️", "#EA580C"),
        unsafe_allow_html=True,
    )
with top_kpi4:
    st.markdown(
        ui.render_kpi_card("Highest Volume Module", f"{top_cluster}", f"High risk cluster", "🏢", "#4F46E5"),
        unsafe_allow_html=True,
    )

st.write("")

# ── Pivot Data Prep ───────────────────────────────────────────────────────────
if view == "Module × Severity":
    pivot = (
        bugs.groupby(["module", "severity"])
        .size()
        .reset_index(name="count")
    )
    pivot["severity"] = pd.Categorical(pivot["severity"], categories=SEV_ORDER, ordered=True)
    pivot = pivot.sort_values("severity")
    heatmap_data = pivot.pivot_table(index="module", columns="severity", values="count", fill_value=0)
    row_label = "Module"
else:
    pivot = (
        bugs[bugs["root_cause"] != "Unknown"]
        .groupby(["root_cause", "severity"])
        .size()
        .reset_index(name="count")
    )
    pivot["severity"] = pd.Categorical(pivot["severity"], categories=SEV_ORDER, ordered=True)
    pivot = pivot.sort_values("severity")
    heatmap_data = pivot.pivot_table(index="root_cause", columns="severity", values="count", fill_value=0)
    row_label = "Root Cause"

# Ensure all severities exist in columns
for s in SEV_ORDER:
    if s not in heatmap_data.columns:
        heatmap_data[s] = 0
heatmap_data = heatmap_data[SEV_ORDER]

# Sort rows by total bugs descending
heatmap_data["Total"] = heatmap_data.sum(axis=1)
heatmap_data = heatmap_data.sort_values("Total", ascending=False)
heatmap_data = heatmap_data.drop(columns=["Total"])

# Handle normalization display
plot_data = heatmap_data.copy()
color_label = "Bug Count"
text_format = "%d"

if norm_mode == "Row Percentage (%)":
    row_sums = plot_data.sum(axis=1).replace(0, 1)
    plot_data = plot_data.div(row_sums, axis=0) * 100
    color_label = "% of Row"
    text_format = "%.1f%%"
elif norm_mode == "Column Percentage (%)":
    col_sums = plot_data.sum(axis=0).replace(0, 1)
    plot_data = plot_data.div(col_sums, axis=1) * 100
    color_label = "% of Severity"
    text_format = "%.1f%%"

# ── Heatmap Visualization ─────────────────────────────────────────────────────
fig = px.imshow(
    plot_data,
    text_auto=".1f" if "%" in norm_mode else True,
    color_continuous_scale="YlOrRd",
    aspect="auto",
    labels={"color": color_label, "x": "Defect Severity", "y": row_label},
)
ui.format_plot(fig, height=500, title=f"{row_label} × Severity Risk Heatmap ({norm_mode})")
st.plotly_chart(fig, use_container_width=True)

# ── Strategic Heatmap Takeaways ───────────────────────────────────────────────
with st.expander("📌 Key Analytical Insights from this Heatmap", expanded=True):
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.markdown(
            """
            **1. Employees & Attendance Concentration:**
            - These two core modules harbor over **70% of total system Blockers**.
            - Regression testing priority score: **Highest Priority**.
            """
        )
    with col_t2:
        st.markdown(
            """
            **2. Hidden Risk Modules (High Severity Ratio):**
            - **Positions** accounts for a small total ticket footprint, yet **67%** of its tickets are Blockers.
            - Low ticket count does **not** equal low operational risk.
            """
        )

# ── Data Table & Export ───────────────────────────────────────────────────────
st.subheader("Raw Distribution Table")
st.dataframe(heatmap_data, use_container_width=True)

csv_data = heatmap_data.to_csv().encode("utf-8")
st.download_button(
    "📥 Download Heatmap Matrix (CSV)",
    data=csv_data,
    file_name=f"defect_heatmap_{view.replace(' ', '_').lower()}.csv",
    mime="text/csv",
)
