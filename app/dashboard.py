import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import joblib
import numpy as np
from pathlib import Path
import sys

# Add parent directory of this file to path so ui is importable
sys.path.append(str(Path(__file__).parent))
import ui

DATA_PATH = Path(__file__).parent.parent / "dataset" / "defects_use this 1120206.xlsx"
MODEL_PATH = Path(__file__).parent.parent / "models" / "risk_model.pkl"

st.set_page_config(
    page_title="HRIS Defect Intelligence | Capstone",
    page_icon="🐞",
    layout="wide",
    initial_sidebar_state="expanded",
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce", format="mixed")
    df["resolved_at"] = pd.to_datetime(df["resolved_at"], errors="coerce", format="mixed")
    for col in ["severity", "module", "type", "status", "priority", "root_cause"]:
        df[col] = df[col].fillna("Unknown").replace("undefined", "Unknown")
    df["resolution_days"] = pd.to_numeric(df["resolution_days"], errors="coerce")
    return df

df = load_data()

# ── Agroxa Vertical Layout Sidebar Navigation (vertical.html) ────────────────
selected_tab = ui.render_agroxa_sidebar(df)

# ── Capstone Hero Header & Top Meta Strip ─────────────────────────────────────
ui.render_capstone_header(
    title="HRIS Defect Intelligence Dashboard",
    subtitle="Enterprise Quality Analytics, Machine Learning Triage, and Defect Cost Optimization",
    badge="MBAN 700 CAPSTONE PROJECT",
    icon="🐞",
)
ui.render_dataset_meta_strip(df)

# ── Executive Pre-Release Decision Gate Card ─────────────────────────────────
if "is_resolved" in df.columns:
    backlog = df[df["is_resolved"] == 0]
else:
    backlog = df[df["status"].isin({"New", "Wontfix", "Backlog", "Triaged", "In progress", "In Progress"})]
backlog_bugs = backlog[backlog["type"] == "Bug"]
if "is_high_risk" in backlog_bugs.columns:
    high_risk_backlog = backlog_bugs[backlog_bugs["is_high_risk"] == 1]
else:
    high_risk_backlog = backlog_bugs[backlog_bugs["severity"].isin(["Blocker", "Critical"])]

if len(high_risk_backlog) > 0:
    counts = high_risk_backlog["status"].value_counts().to_dict()
    detail_str = ", ".join(f"<b>{v}</b> {k}" for k, v in counts.items())
    gate_badge = "🔴 [BLOCK RELEASE] — CRITICAL DEFECTS UNRESOLVED"
    gate_bg, gate_border, gate_color = "#FEECEB", "#F16C69", "#721C24"
    gate_msg = f"<b>{len(high_risk_backlog)} high-risk Critical defect(s)</b> ({detail_str}) remain unresolved across active backlog. Production deployment is strictly gated until all Critical vulnerabilities receive QA sign-off and hotfix verification."
elif len(backlog) > 10:
    gate_badge = "🟡 [INVESTIGATE / VERIFY] — MODERATE BACKLOG ACCUMULATION"
    gate_bg, gate_border, gate_color = "#FEF7E9", "#F5B225", "#856404"
    gate_msg = f"Zero Critical defects detected, but <b>{len(backlog)} moderate/low-priority items</b> remain unresolved. Pre-release regression audit recommended before signing off."
else:
    gate_badge = "🟢 [PASS] — CLEARED FOR PRODUCTION DEPLOYMENT"
    gate_bg, gate_border, gate_color = "#EBF6F3", "#35A989", "#155724"
    gate_msg = "Quality gating criteria satisfied. Zero high-risk Critical defects and minimal open backlog. Deployment cleared for staging/production release."

st.markdown(
    f"""
    <div style="background: {gate_bg}; border-left: 4px solid {gate_border}; border-radius: 4px; padding: 14px 18px; margin-bottom: 16px; box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.44);">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
            <span style="font-size: 0.82rem; font-weight: 700; color: {gate_border}; letter-spacing: 0.5px; text-transform: uppercase;">
                {gate_badge}
            </span>
        </div>
        <div style="font-size: 0.88rem; color: {gate_color}; line-height: 1.45;">
            {gate_msg}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1: EXECUTIVE OVERVIEW
# ══════════════════════════════════════════════════════════════════════════════
if selected_tab == "Executive Overview":
    bugs = df[df["type"] == "Bug"]
    high_risk = bugs[bugs["is_high_risk"] == 1] if "is_high_risk" in bugs.columns else bugs[bugs["severity"] == "Critical"]
    resolved_count = int((df["is_resolved"] == 1).sum()) if "is_resolved" in df.columns else int(df["status"].isin(["Verified", "Done"]).sum())
    res_rate = (resolved_count / len(df) * 100) if len(df) > 0 else 0
    new_open = int((df["status"] == "New").sum())
    wontfix_open = int((df["status"] == "Wontfix").sum())

    kpi_cols = st.columns(5)
    with kpi_cols[0]:
        st.markdown(ui.render_kpi_card("Total Tickets", f"{len(df):,}", f"{df['module'].nunique()} Modules Tracked", "📋", "#1B82EC"), unsafe_allow_html=True)
    with kpi_cols[1]:
        st.markdown(ui.render_kpi_card("Defect Bugs", f"{len(bugs):,}", f"{len(bugs)/len(df)*100:.1f}% of total volume", "🐞", "#29BBE3"), unsafe_allow_html=True)
    with kpi_cols[2]:
        st.markdown(ui.render_kpi_card("High Risk (Critical)", f"{len(high_risk):,}", f"{len(high_risk)/len(bugs)*100:.1f}% of all bugs", "🚨", "#F16C69"), unsafe_allow_html=True)
    with kpi_cols[3]:
        st.markdown(ui.render_kpi_card("Unresolved Backlog", f"{len(backlog):,}", f"{new_open} New · {wontfix_open} Wontfix ({len(high_risk_backlog)} Critical)", "⏳", "#F5B225"), unsafe_allow_html=True)
    with kpi_cols[4]:
        st.markdown(ui.render_kpi_card("Resolution Rate", f"{res_rate:.1f}%", f"{resolved_count:,} Verified", "✅", "#35A989"), unsafe_allow_html=True)

    st.write("")

    col_left, col_right = st.columns(2)
    with col_left:
        mod_sev = df.groupby(["module", "severity"]).size().reset_index(name="count")
        fig_mod = px.bar(
            mod_sev,
            x="module",
            y="count",
            color="severity",
            title="Ticket Volume by Module & Severity",
            color_discrete_map=ui.SEV_COLORS,
            labels={"count": "Tickets", "module": "Module", "severity": "Severity"},
        )
        fig_mod.update_layout(xaxis={"categoryorder": "total descending"}, barmode="stack")
        ui.format_plot(fig_mod, height=380)
        st.plotly_chart(fig_mod, use_container_width=True)

    with col_right:
        type_counts = df["type"].value_counts().reset_index()
        type_counts.columns = ["type", "count"]
        fig_type = px.pie(
            type_counts,
            names="type",
            values="count",
            title="Ticket Distribution by Type",
            hole=0.45,
            color_discrete_sequence=["#1B82EC", "#29BBE3", "#35A989", "#F5B225", "#F16C69", "#98A6AD"],
        )
        fig_type.update_traces(textposition="inside", textinfo="percent+label")
        ui.format_plot(fig_type, height=380)
        st.plotly_chart(fig_type, use_container_width=True)

    st.markdown("---")

    col_rc, col_sla = st.columns([3, 2])
    with col_rc:
        st.subheader("Root Cause Distribution (Bugs)")
        rc_series = bugs["root_cause"].apply(lambda x: "Other / Narrative" if len(str(x)) > 40 else str(x))
        rc = rc_series[rc_series != "Unknown"].value_counts().reset_index()
        rc.columns = ["root_cause", "count"]
        rc["percent"] = (rc["count"] / rc["count"].sum() * 100).round(1)

        fig_rc = px.bar(
            rc,
            x="count",
            y="root_cause",
            orientation="h",
            color="count",
            color_continuous_scale=["#E8F2FD", "#1B82EC"],
            labels={"count": "Bug Count", "root_cause": "Root Cause"},
            text=rc["percent"].apply(lambda p: f"{p:.1f}%"),
        )
        fig_rc.update_traces(textposition="outside")
        fig_rc.update_layout(coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        ui.format_plot(fig_rc, height=360)
        st.plotly_chart(fig_rc, use_container_width=True)

        narrative_rc = int((bugs["root_cause"].astype(str).str.len() > 40).sum())
        missing_rc = int((bugs["root_cause"] == "Unknown").sum()) + narrative_rc
        if missing_rc > 0:
            st.caption(f"ℹ️ **Data Hygiene Notice:** {missing_rc} bugs ({missing_rc / len(bugs) * 100:.1f}%) have unstandardized narrative or missing root cause labels.")

    with col_sla:
        st.subheader("Resolution Efficiency by Severity")
        res_summary = (
            bugs.groupby("severity")["resolution_days"]
            .agg(avg_days="mean", median_days="median", count="count")
            .reset_index()
        )
        sev_order_map = {"Critical": 0, "Major": 1, "Minor": 2, "Trivial": 3, "Unknown": 4}
        res_summary["sort_order"] = res_summary["severity"].map(sev_order_map).fillna(99)
        res_summary = res_summary.sort_values("sort_order")

        fig_res = px.bar(
            res_summary,
            x="severity",
            y="avg_days",
            color="severity",
            color_discrete_map=ui.SEV_COLORS,
            labels={"avg_days": "Avg Days to Resolve", "severity": "Severity"},
            text=res_summary["avg_days"].apply(lambda d: f"{d:.1f}d" if pd.notna(d) else "N/A"),
        )
        fig_res.update_traces(textposition="outside")
        fig_res.update_layout(showlegend=False)
        ui.format_plot(fig_res, height=360)
        st.plotly_chart(fig_res, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2: MODULE HEATMAP
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "🔥 Module Heatmap":
    SEV_ORDER = [s for s in ["Critical", "Major", "Minor", "Trivial", "Unknown"] if s in df["severity"].unique()]

    bugs_all = df[df["type"] == "Bug"]
    mod_bug_counts = bugs_all["module"].value_counts()
    top1_mod = mod_bug_counts.index[0]
    top1_cnt = int(mod_bug_counts.iloc[0])
    crit_bugs = bugs_all[bugs_all["severity"] == "Critical"]
    top_crit_counts = crit_bugs["module"].value_counts()
    top_crit_mod = top_crit_counts.index[0] if len(top_crit_counts) > 0 else "N/A"
    top_crit_cnt = int(top_crit_counts.iloc[0]) if len(top_crit_counts) > 0 else 0
    top4_crit_share = (top_crit_counts.head(4).sum() / max(len(crit_bugs), 1)) * 100
    mod_crit_rate = (crit_bugs["module"].value_counts() / mod_bug_counts * 100).dropna().sort_values(ascending=False)
    highest_rate_mod = mod_crit_rate.index[0] if len(mod_crit_rate) > 0 else "N/A"
    highest_rate_val = float(mod_crit_rate.iloc[0]) if len(mod_crit_rate) > 0 else 0.0
    highest_rate_crit_n = int(top_crit_counts.get(highest_rate_mod, 0))
    highest_rate_tot_n = int(mod_bug_counts.get(highest_rate_mod, 0))

    # ── Agroxa Mini-Stat Cards for Tab 2 ──
    kpi2_c = st.columns(4)
    with kpi2_c[0]:
        st.markdown(ui.render_kpi_card("Top Bug Hotspot", top1_mod, f"{top1_cnt} Bugs ({top1_cnt/len(bugs_all)*100:.1f}%)", "🏢", "#1B82EC"), unsafe_allow_html=True)
    with kpi2_c[1]:
        st.markdown(ui.render_kpi_card("Top Critical Cluster", top_crit_mod, f"{top_crit_cnt} Critical Bugs", "⏱️", "#29BBE3"), unsafe_allow_html=True)
    with kpi2_c[2]:
        st.markdown(ui.render_kpi_card("Critical Concentration", f"{top4_crit_share:.1f}%", "Top 4 Modules Combined", "🚨", "#F16C69"), unsafe_allow_html=True)
    with kpi2_c[3]:
        st.markdown(ui.render_kpi_card("Highest Critical Rate", f"{highest_rate_val:.1f}%", f"{highest_rate_mod} ({highest_rate_crit_n}/{highest_rate_tot_n})", "⚠️", "#F5B225"), unsafe_allow_html=True)

    st.write("")

    c_view, c_stat, c_metric = st.columns([2, 3, 2])
    with c_view:
        h_view = st.radio("Heatmap Dimension", ["Module × Severity", "Root Cause × Severity"], horizontal=True, key="h_dim")
    with c_stat:
        all_statuses = sorted(df["status"].unique().tolist())
        selected_statuses = st.multiselect("Filter by Ticket Status", all_statuses, default=all_statuses, key="h_stat")
    with c_metric:
        norm_mode = st.selectbox("Display Metric", ["Absolute Bug Count", "Row Percentage (%)", "Column Percentage (%)"], key="h_norm")

    bugs_h = df[(df["type"] == "Bug") & (df["status"].isin(selected_statuses))].copy()
    bugs_h["root_cause_clean"] = bugs_h["root_cause"].apply(lambda x: "Other / Narrative" if len(str(x)) > 40 else str(x))

    if h_view == "Module × Severity":
        pivot = bugs_h.groupby(["module", "severity"]).size().reset_index(name="count")
        pivot["severity"] = pd.Categorical(pivot["severity"], categories=SEV_ORDER, ordered=True)
        pivot = pivot.sort_values("severity")
        heatmap_data = pivot.pivot_table(index="module", columns="severity", values="count", fill_value=0)
        row_label = "Module"
    else:
        pivot = (
            bugs_h[bugs_h["root_cause_clean"] != "Unknown"]
            .groupby(["root_cause_clean", "severity"])
            .size()
            .reset_index(name="count")
        )
        pivot["severity"] = pd.Categorical(pivot["severity"], categories=SEV_ORDER, ordered=True)
        pivot = pivot.sort_values("severity")
        heatmap_data = pivot.pivot_table(index="root_cause_clean", columns="severity", values="count", fill_value=0)
        row_label = "Root Cause"

    for s in SEV_ORDER:
        if s not in heatmap_data.columns:
            heatmap_data[s] = 0
    heatmap_data = heatmap_data[SEV_ORDER]
    heatmap_data["Total"] = heatmap_data.sum(axis=1)
    heatmap_data = heatmap_data.sort_values("Total", ascending=False).drop(columns=["Total"])

    plot_data = heatmap_data.copy()
    color_label = "Bug Count"
    if norm_mode == "Row Percentage (%)":
        row_sums = plot_data.sum(axis=1).replace(0, 1)
        plot_data = plot_data.div(row_sums, axis=0) * 100
        color_label = "% of Row"
    elif norm_mode == "Column Percentage (%)":
        col_sums = plot_data.sum(axis=0).replace(0, 1)
        plot_data = plot_data.div(col_sums, axis=1) * 100
        color_label = "% of Severity"

    fig_heat = px.imshow(
        plot_data,
        text_auto=".1f" if "%" in norm_mode else True,
        color_continuous_scale="YlOrRd",
        aspect="auto",
        labels={"color": color_label, "x": "Defect Severity", "y": row_label},
    )
    ui.format_plot(fig_heat, height=480, title=f"{row_label} × Severity Risk Heatmap ({norm_mode})")
    st.plotly_chart(fig_heat, use_container_width=True)

    top4_names = ", ".join(top_crit_counts.head(4).index.tolist())
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.markdown(
            f"""
            <div class="content-card">
                <b>📌 Takeaway 1 — Top Critical Defect Hotspots:</b><br>
                {top4_names} accumulate <b>{top4_crit_share:.1f}%</b> ({int(top_crit_counts.head(4).sum())} of {len(crit_bugs)}) of all Critical bugs. Prioritize automated regression suites here.
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_t2:
        st.markdown(
            f"""
            <div class="content-card">
                <b>📌 Takeaway 2 — High-Risk Density Anomaly ({highest_rate_mod}):</b><br>
                {highest_rate_mod} has {highest_rate_tot_n} total bugs, yet <b>{highest_rate_val:.1f}%</b> ({highest_rate_crit_n} tickets) are Critical. Low ticket volume must not be mistaken for low operational risk.
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.dataframe(heatmap_data, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3: DEFECT TRENDS & VELOCITY
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "📈 Defect Trends":
    t_c1, t_c2, t_c3, t_c4 = st.columns(4)
    with t_c1:
        t_modules = ["All Modules"] + sorted(df["module"].unique().tolist())
        sel_t_mod = st.selectbox("Module Filter", t_modules, key="trend_mod")
    with t_c2:
        t_types = ["All Types"] + sorted(df["type"].unique().tolist())
        sel_t_type = st.selectbox("Type Filter", t_types, key="trend_type")
    with t_c3:
        t_sevs = ["All Severities"] + [s for s in ["Critical", "Major", "Minor", "Trivial", "Unknown"] if s in df["severity"].unique()]
        sel_t_sev = st.selectbox("Severity Filter", t_sevs, key="trend_sev")
    with t_c4:
        t_freq = st.selectbox("Granularity", ["Weekly (W)", "Bi-Weekly (2W)", "Monthly (M)"], key="trend_freq")

    f_df = df.copy()
    if sel_t_mod != "All Modules":
        f_df = f_df[f_df["module"] == sel_t_mod]
    if sel_t_type != "All Types":
        f_df = f_df[f_df["type"] == sel_t_type]
    if sel_t_sev != "All Severities":
        f_df = f_df[f_df["severity"] == sel_t_sev]

    freq_cd = "W" if "Weekly" in t_freq and "Bi" not in t_freq else ("2W" if "Bi-Weekly" in t_freq else "M")

    filed_df = f_df.dropna(subset=["created_at"]).set_index("created_at").resample(freq_cd).size().reset_index(name="filed")
    filed_df["rolling_avg"] = filed_df["filed"].rolling(window=3, min_periods=1).mean().round(1)

    res_df = f_df.dropna(subset=["resolved_at"]).set_index("resolved_at").resample(freq_cd).size().reset_index(name="resolved")
    res_df.rename(columns={"resolved_at": "created_at"}, inplace=True)

    trend_comb = pd.merge(filed_df, res_df, on="created_at", how="outer").fillna(0).sort_values("created_at")
    trend_comb["net_growth"] = trend_comb["filed"] - trend_comb["resolved"]
    trend_comb["cum_filed"] = trend_comb["filed"].cumsum()
    trend_comb["cum_resolved"] = trend_comb["resolved"].cumsum()

    # ── Agroxa Mini-Stat Cards for Tab 3 ──
    tot_filed = trend_comb["filed"].sum()
    tot_res = trend_comb["resolved"].sum()
    net_diff = tot_filed - tot_res
    avg_vel = trend_comb["filed"].mean() if len(trend_comb) > 0 else 0

    kpi3_c = st.columns(4)
    with kpi3_c[0]:
        st.markdown(ui.render_kpi_card("Total Filed", f"{tot_filed:,.0f}", "Defect inflow volume", "📥", "#1B82EC"), unsafe_allow_html=True)
    with kpi3_c[1]:
        st.markdown(ui.render_kpi_card("Total Resolved", f"{tot_res:,.0f}", "Remediation outflow", "📤", "#35A989"), unsafe_allow_html=True)
    with kpi3_c[2]:
        st.markdown(ui.render_kpi_card("Net Backlog Delta", f"{net_diff:+,.0f}", "Unresolved intake margin", "⚖️", "#F16C69" if net_diff > 0 else "#35A989"), unsafe_allow_html=True)
    with kpi3_c[3]:
        st.markdown(ui.render_kpi_card("Periodic Velocity", f"{avg_vel:.1f}/per", "Mean intake pace", "⚡", "#F5B225"), unsafe_allow_html=True)

    st.write("")

    tc_left, tc_right = st.columns(2)
    with tc_left:
        fig_in = go.Figure()
        fig_in.add_trace(go.Bar(
            x=trend_comb["created_at"], y=trend_comb["filed"],
            name="Tickets Filed", marker_color="rgba(27, 130, 236, 0.4)",
            marker_line=dict(width=1, color="#1B82EC"),
        ))
        fig_in.add_trace(go.Scatter(
            x=trend_comb["created_at"], y=trend_comb["rolling_avg"],
            mode="lines+markers", name="3-Period Moving Avg",
            line=dict(color="#F16C69", width=2.5), marker=dict(size=4),
        ))
        ui.format_plot(fig_in, height=360, title="Defect Intake Velocity & Moving Average")
        st.plotly_chart(fig_in, use_container_width=True)

    with tc_right:
        fig_flow = go.Figure()
        fig_flow.add_trace(go.Scatter(
            x=trend_comb["created_at"], y=trend_comb["filed"],
            mode="lines+markers", name="Filed (Inflow)", line=dict(color="#F16C69", width=2),
        ))
        fig_flow.add_trace(go.Scatter(
            x=trend_comb["created_at"], y=trend_comb["resolved"],
            mode="lines+markers", name="Resolved (Outflow)", line=dict(color="#35A989", width=2),
        ))
        ui.format_plot(fig_flow, height=360, title="Inflow vs. Outflow Resolution Rate")
        st.plotly_chart(fig_flow, use_container_width=True)

    c_net, c_cum = st.columns(2)
    with c_net:
        fig_net = px.bar(
            trend_comb, x="created_at", y="net_growth",
            title="Net Backlog Inflow Differential (Filed - Resolved)",
            color="net_growth", color_continuous_scale=["#35A989", "#E9ECEF", "#F16C69"],
            labels={"net_growth": "Net Intake", "created_at": "Period"},
        )
        fig_net.update_layout(coloraxis_showscale=False)
        ui.format_plot(fig_net, height=340)
        st.plotly_chart(fig_net, use_container_width=True)

    with c_cum:
        fig_cum = go.Figure()
        fig_cum.add_trace(go.Scatter(
            x=trend_comb["created_at"], y=trend_comb["cum_filed"],
            mode="lines", name="Cumulative Filed", line=dict(color="#1B82EC", width=2),
            fill="tozeroy", fillcolor="rgba(27, 130, 236, 0.08)",
        ))
        fig_cum.add_trace(go.Scatter(
            x=trend_comb["created_at"], y=trend_comb["cum_resolved"],
            mode="lines", name="Cumulative Resolved", line=dict(color="#35A989", width=2),
        ))
        ui.format_plot(fig_cum, height=340, title="Cumulative Defect Inflow vs. Burnup Curve")
        st.plotly_chart(fig_cum, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4: ML RISK SCORES & SIMULATOR
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "🤖 ML Risk Scores":
    if not MODEL_PATH.exists():
        st.error("Trained model artifact not found at `models/risk_model.pkl`.")
    else:
        bundle = joblib.load(MODEL_PATH)
        pipe   = bundle.get("pipeline")

        score_df = df.copy()
        score_df["title"] = score_df["title"].fillna("")
        score_df["description"] = score_df["description"].fillna("")
        score_df["text"] = score_df["title"] + " " + score_df["description"].str.slice(0, 300)
        score_df["module"] = score_df["module"].fillna("Unknown")
        score_df["priority"] = score_df["priority"].fillna("Medium")

        threshold = bundle.get("threshold", 0.452)
        threshold_pct = round(threshold * 100, 1)

        if pipe is not None:
            score_df["risk_score"] = (pipe.predict_proba(score_df[["text", "module", "priority"]])[:, 1] * 100).round(1)
        else:
            score_df["risk_score"] = 50.0

        score_df["risk_tier"] = score_df["risk_score"].apply(
            lambda s: f"Critical/High (≥{threshold_pct}%)" if s >= threshold_pct else (f"Moderate (10.0-{threshold_pct-0.1:.1f}%)" if s >= 10.0 else "Low (<10.0%)")
        )

        # ── Agroxa Mini-Stat Cards for Tab 4 ──
        high_risk_classified = len(score_df[score_df["risk_score"] >= threshold_pct])
        bundle_metrics = bundle.get("metrics", {})
        cv_auc = bundle_metrics.get("cv_roc_auc", 0.9809)
        test_auc = bundle_metrics.get("test_roc_auc", 0.9906)
        recall_20 = bundle_metrics.get("recall_20_effort", 0.962)

        kpi4_c = st.columns(4)
        with kpi4_c[0]:
            st.markdown(ui.render_kpi_card("Test ROC-AUC", f"{test_auc:.3f}", "Weighted Random Forest", "🎯", "#1B82EC"), unsafe_allow_html=True)
        with kpi4_c[1]:
            st.markdown(ui.render_kpi_card("Calibrated Cutoff", f"{threshold_pct:.1f}%", "5-Fold OOF Cost Calibrated", "⚖️", "#F16C69"), unsafe_allow_html=True)
        with kpi4_c[2]:
            st.markdown(ui.render_kpi_card("High-Risk Flagged", f"{high_risk_classified:,}", f"{(high_risk_classified/len(score_df)*100):.1f}% of catalog", "🚨", "#F5B225"), unsafe_allow_html=True)
        with kpi4_c[3]:
            st.markdown(ui.render_kpi_card("Effort Efficiency", f"{recall_20*100:.1f}%", "Recall @ 20% QA Inspection", "💡", "#35A989"), unsafe_allow_html=True)

        st.write("")

        # ── Live Interactive Risk Simulator Card ──────────────────────────────
        st.markdown(
            """
            <div class="content-card" style="border-left: 4px solid #1B82EC;">
                <h4 style="margin:0 0 4px 0; color:#323A46;">🧪 Live Interactive Defect Risk Simulator (NLP + Metadata Engine)</h4>
                <p style="font-size:0.85rem; color:#707070; margin:0 0 12px 0;">
                    Enter an incoming defect title/symptom, subsystem module, and priority to run real-time inference:
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        sim_c1, sim_c2, sim_c3 = st.columns([3, 4, 3])
        with sim_c1:
            all_mods = bundle.get("modules", sorted(df["module"].dropna().unique().tolist()))
            sim_module = st.selectbox("Subsystem Module", all_mods, key="sim_m")
            sim_priority = st.selectbox("Intake Priority", ["High", "Medium", "Low"], index=0, key="sim_p")
        with sim_c2:
            sim_title = st.text_area(
                "Defect Title / Stack Trace Symptoms",
                value="Internal Server Error 500 when updating record in database exception",
                height=100,
                key="sim_title",
            )
        with sim_c3:
            if pipe is not None:
                sim_input = pd.DataFrame([{
                    "text": sim_title,
                    "module": sim_module,
                    "priority": sim_priority,
                }])
                sim_proba = pipe.predict_proba(sim_input)[0, 1] * 100
            else:
                sim_proba = 0.0

            if sim_proba >= threshold_pct:
                b_color, b_bg, tag = "#F16C69", "#FEECEB", f"HIGH OPERATIONAL RISK (≥{threshold_pct}%)"
            elif sim_proba >= 10.0:
                b_color, b_bg, tag = "#F5B225", "#FEF7E9", "MODERATE RISK"
            else:
                b_color, b_bg, tag = "#35A989", "#EBF6F3", "LOW RISK"

            st.markdown(
                f"""
                <div style="background: {b_bg}; border: 1px solid {b_color}; border-radius: 4px; padding: 14px 16px; margin-top: 4px; box-shadow: 0 0 13px 0 rgba(236, 236, 241, 0.5);">
                    <div style="font-size: 0.72rem; font-weight: 700; color: {b_color}; text-transform: uppercase; letter-spacing: 0.5px;">
                        Model Predicted Output: {tag}
                    </div>
                    <div style="font-size: 1.85rem; font-weight: 700; color: {b_color}; line-height: 1.1; margin-top: 4px;">
                        {sim_proba:.1f}% Probability
                    </div>
                    <div style="font-size: 0.76rem; color: #495057; margin-top: 4px;">
                        OOF ROC-AUC: <b>{cv_auc:.3f}</b> · Test ROC-AUC: <b>{test_auc:.3f}</b> · Cutoff: <b>{threshold_pct}%</b>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.write("")

        d_c1, d_c2 = st.columns([3, 2])
        with d_c1:
            fig_hist = px.histogram(
                score_df, x="risk_score", nbins=25,
                color_discrete_sequence=["#1B82EC"],
                labels={"risk_score": "Model Risk Score (%)", "count": "Tickets"},
            )
            fig_hist.add_vline(x=threshold_pct, line_dash="dash", line_color="#F16C69", line_width=2, annotation_text=f"Calibrated Cutoff ({threshold_pct}%)")
            ui.format_plot(fig_hist, height=340, title="Predicted Risk Score Density Distribution")
            st.plotly_chart(fig_hist, use_container_width=True)

        with d_c2:
            mod_risk = score_df.groupby("module")["risk_score"].mean().reset_index().sort_values("risk_score", ascending=True)
            fig_mod_risk = px.bar(
                mod_risk, x="risk_score", y="module", orientation="h",
                color="risk_score", color_continuous_scale=["#FEF7E9", "#F16C69"],
                labels={"risk_score": "Avg Risk (%)", "module": "Module"},
                text=mod_risk["risk_score"].apply(lambda r: f"{r:.1f}%"),
            )
            fig_mod_risk.update_traces(textposition="outside")
            ui.format_plot(fig_mod_risk, height=340, title="Subsystem Mean Risk Index")
            st.plotly_chart(fig_mod_risk, use_container_width=True)

        st.subheader("Top Prioritized High-Risk Worklist")
        top_tickets = score_df.nlargest(20, "risk_score")[
            ["ticket_id", "module", "severity", "type", "status", "risk_score", "title"]
        ]
        st.dataframe(
            top_tickets,
            use_container_width=True,
            hide_index=True,
            column_config={
                "risk_score": st.column_config.ProgressColumn("Risk Score", format="%.1f%%", min_value=0, max_value=100),
            },
        )


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5: PAF COST FRAMEWORK + KNAPSACK OPTIMIZER
# Prevention · Appraisal · Failure (Internal + External)
# Calibrated 1:4:15 Agile SaaS shift-left multiplier + Philippine statutory overlays
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "💰 Cost Estimator":

    # ── PAF constants ──────────────────────────────────────────────────────────
    _BOEHM_PREV = 1;  _BOEHM_STAG = 4;  _BOEHM_PROD = 15
    _ESCAPE_RATE = {"Critical": 0.20, "Major": 0.10, "Minor": 0.05, "Trivial": 0.02, "Unknown": 0.05}
    _STAT_ELIGIBLE = {"Critical", "Major"}
    _DOMAIN_MULT = {
        "Payroll": 3.5, "Compliance": 3.0, "Attendance": 2.5,
        "Employees": 2.0, "Leave Management": 1.5, "Users": 1.5,
        "Audit Logs": 1.0, "Authentication & Gateway": 1.0, "Dashboard": 1.0,
        "Documentation & Support": 1.0, "Expenses": 1.0, "Performance": 1.0,
        "Profile & Account Settings": 1.0, "Settings & RBAC Management": 1.0,
    }
    _STAT_MODS = {
        "Payroll":          {"BIR 25% Tax & Remittance Surcharge": 0.25},
        "Compliance":       {"RA 10173 Data Privacy Act Exposure": 0.15},
        "Attendance":       {"DOLE & Statutory Timekeeping": 0.10},
        "Leave Management": {"DOLE Statutory Leave Compliance": 0.05},
    }
    def _stat_rate(m): return sum(_STAT_MODS.get(m, {}).values())

    def _knapsack(weights, values, capacity):
        n = len(weights)
        dp = np.zeros((n + 1, capacity + 1), dtype=np.float64)
        for i in range(1, n + 1):
            w = int(weights[i - 1]); v = float(values[i - 1])
            dp[i] = dp[i - 1].copy()
            if w <= capacity:
                dp[i, w:] = np.maximum(dp[i-1, w:], dp[i-1, :capacity+1-w] + v)
        sel = []; c = capacity
        for i in range(n, 0, -1):
            if dp[i, c] != dp[i-1, c]:
                sel.append(i - 1); c -= int(weights[i-1])
        return sel, float(dp[n, capacity]), dp[n]

    # ── Tabs ───────────────────────────────────────────────────────────────────
    tab_paf, tab_knapsack, tab_labor = st.tabs([
        "🏗️ PAF Cost Framework",
        "🎒 Knapsack Budget Optimizer",
        "⚙️ Severity-Weighted Labor Model",
    ])

    # ── TAB A: PAF Cost Framework ──────────────────────────────────────────────
    with tab_paf:
        st.markdown("#### PAF Model Configuration")
        st.caption(
            "Base engineering fix hours per severity, blended developer rate, and statutory overlay toggle. "
            "Costs are scaled by the calibrated 1:4:15 Agile SaaS multiplier, severity escape rates, and HRIS domain risk weights."
        )
        p1, p2, p3, p4, p5, p6 = st.columns(6)
        _fix = {
            "Critical": p1.number_input("Critical (hrs)", value=8, min_value=1, key="p_c"),
            "Major":    p2.number_input("Major (hrs)",    value=4, min_value=1, key="p_mj"),
            "Minor":    p3.number_input("Minor (hrs)",    value=2, min_value=1, key="p_mn"),
            "Trivial":  p4.number_input("Trivial (hrs)",  value=1, min_value=1, key="p_t"),
            "Unknown":  1,
        }
        _rate      = p5.number_input("Rate (₱/hr)", value=500, min_value=50, step=50, key="p_rate")
        _stat_on   = p6.toggle("Statutory Overlays", value=True)

        paf = df.copy()
        paf["base_hrs"]       = paf["severity"].map(_fix).fillna(1)
        paf["domain_mult"]    = paf["domain_multiplier"] if "domain_multiplier" in paf.columns else paf["module"].map(_DOMAIN_MULT).fillna(1.0)
        paf["esc_rate"]       = paf["severity"].map(_ESCAPE_RATE).fillna(0.05)
        _raw_stat             = paf["statutory_penalty_rate"] if "statutory_penalty_rate" in paf.columns else paf["module"].apply(_stat_rate)
        paf["stat_rate"]      = np.where(paf["severity"].isin(_STAT_ELIGIBLE), _raw_stat, 0.0) if _stat_on else 0.0
        paf["c_prevention"]   = paf["base_hrs"] * _rate * _BOEHM_PREV
        paf["c_internal"]     = paf["base_hrs"] * _rate * paf["domain_mult"] * _BOEHM_STAG * (1 - paf["esc_rate"])
        paf["c_ext_base"]     = paf["base_hrs"] * _rate * paf["domain_mult"] * _BOEHM_PROD * paf["esc_rate"]
        paf["c_statutory"]    = paf["c_ext_base"] * paf["stat_rate"]
        paf["c_external"]     = paf["c_ext_base"] + paf["c_statutory"]

        tot_prev = paf["c_prevention"].sum()
        tot_int  = paf["c_internal"].sum()
        tot_ext  = paf["c_external"].sum()
        tot_stat = paf["c_statutory"].sum()

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            st.markdown(ui.render_kpi_card("C_Prevention", f"₱{tot_prev:,.0f}", f"1× baseline · {len(paf):,} tickets", "🛡️", "#35A989"), unsafe_allow_html=True)
        with k2:
            st.markdown(ui.render_kpi_card("C_Internal Failure", f"₱{tot_int:,.0f}", "4× staging fix cost (caught in QA)", "🔧", "#F5B225"), unsafe_allow_html=True)
        with k3:
            st.markdown(ui.render_kpi_card("C_External Failure", f"₱{tot_ext:,.0f}", "15× production escape + Crit/Maj penalties", "🚨", "#F16C69"), unsafe_allow_html=True)
        with k4:
            st.markdown(ui.render_kpi_card("Statutory Exposure", f"₱{tot_stat:,.0f}", "BIR · DOLE · SSS" if _stat_on else "Overlays disabled", "⚖️", "#29BBE3"), unsafe_allow_html=True)

        st.write("")

        by_mod_paf = (
            paf.groupby("module")
            .agg(prevention=("c_prevention","sum"), internal=("c_internal","sum"), external=("c_external","sum"))
            .sort_values("external", ascending=False).reset_index()
        )
        fig_paf = go.Figure()
        fig_paf.add_trace(go.Bar(name="Prevention (1×)",        x=by_mod_paf["module"], y=by_mod_paf["prevention"], marker_color="#35A989"))
        fig_paf.add_trace(go.Bar(name="Staging Fix (4×)",       x=by_mod_paf["module"], y=by_mod_paf["internal"],   marker_color="#F5B225"))
        fig_paf.add_trace(go.Bar(name="Production Escape (15×)", x=by_mod_paf["module"], y=by_mod_paf["external"],  marker_color="#F16C69"))
        fig_paf.update_layout(barmode="group", title="PAF Cost Comparison by HRIS Module — Prevention vs. Staging vs. Production (₱)")
        ui.format_plot(fig_paf, height=420)
        st.plotly_chart(fig_paf, use_container_width=True)

        st.info(
            f"**Calibrated Shift-Left Proof:** Staging fixes cost **{tot_int/max(tot_prev,1):.1f}×** prevention; "
            f"escaped production hotfixes cost **{tot_ext/max(tot_prev,1):.1f}×** prevention under the calibrated 1:4:15 Agile SaaS model (grounded in Boehm, 1981; Krasner, 2022)."
        )

        if _stat_on:
            st.markdown("#### Philippine Statutory Risk Overlay Detail")
            stat_rows = []
            for _mod, _penalties in _STAT_MODS.items():
                _mdf = paf[paf["module"] == _mod]
                if len(_mdf) == 0: continue
                _base = _mdf["c_ext_base"].sum()
                for _name, _r in _penalties.items():
                    stat_rows.append({"Module": _mod, "Statutory Risk Item": _name, "Rate": f"{_r*100:.0f}%",
                                      "Tickets": len(_mdf), "Exposure (₱)": _base * _r})
            if stat_rows:
                st.dataframe(
                    pd.DataFrame(stat_rows).sort_values("Exposure (₱)", ascending=False),
                    use_container_width=True, hide_index=True,
                    column_config={"Exposure (₱)": st.column_config.NumberColumn("Exposure (₱)", format="₱%.0f")},
                )

        st.markdown("#### PAF Module Summary")
        _disp = by_mod_paf.copy()
        _disp["shift_left_savings"] = _disp["external"] - _disp["prevention"]
        st.dataframe(
            _disp, use_container_width=True, hide_index=True,
            column_config={
                "module":             st.column_config.TextColumn("Module"),
                "prevention":         st.column_config.NumberColumn("C_Prevention (₱)",       format="₱%.0f"),
                "internal":           st.column_config.NumberColumn("C_Internal Failure (₱)", format="₱%.0f"),
                "external":           st.column_config.NumberColumn("C_External Failure (₱)", format="₱%.0f"),
                "shift_left_savings": st.column_config.NumberColumn("Shift-Left Savings (₱)", format="₱%.0f"),
            },
        )

    # ── TAB B: Knapsack Budget Optimizer ──────────────────────────────────────
    with tab_knapsack:
        st.markdown("#### QA Inspection Budget Optimizer")
        st.caption(
            "Selects the set of defect tickets that maximizes avoided production liability "
            "within a finite QA sprint capacity. Uses exact 0/1 Knapsack dynamic programming."
        )
        kc1, kc2, kc3, kc4, kc5 = st.columns(5)
        _insp = {
            "Critical": kc1.number_input("Critical (hrs)", value=4, min_value=1, key="k_c"),
            "Major":    kc2.number_input("Major (hrs)",    value=2, min_value=1, key="k_mj"),
            "Minor":    kc3.number_input("Minor (hrs)",    value=1, min_value=1, key="k_mn"),
            "Trivial":  kc4.number_input("Trivial (hrs)",  value=1, min_value=1, key="k_t"),
            "Unknown":  1,
        }
        _krate = kc5.number_input("Rate (₱/hr)", value=500, min_value=50, step=50, key="k_rate")
        _budget = st.slider("Available QA Sprint Capacity (hours)", 10, 300, 80, 10)

        kdf = df.copy()
        kdf["weight"]       = kdf["severity"].map(_insp).fillna(1).astype(int)
        kdf["domain_mult"]  = kdf["domain_multiplier"] if "domain_multiplier" in kdf.columns else kdf["module"].map(_DOMAIN_MULT).fillna(1.0)
        kdf["stat_rate"]    = np.where(
            kdf["severity"].isin(_STAT_ELIGIBLE),
            kdf["statutory_penalty_rate"] if "statutory_penalty_rate" in kdf.columns else kdf["module"].apply(_stat_rate),
            0.0,
        )
        kdf["base_hrs"]     = kdf["severity"].map({"Critical": 8, "Major": 4, "Minor": 2, "Trivial": 1, "Unknown": 1}).fillna(1)
        kdf["c_avoided"]    = kdf["base_hrs"] * _krate * kdf["domain_mult"] * (_BOEHM_PROD * (1 + kdf["stat_rate"]) - _BOEHM_STAG)

        _widx, _wval, _wrow = _knapsack(kdf["weight"].values.astype(int), kdf["c_avoided"].values, _budget)
        _sel_df   = kdf.iloc[_widx].copy()
        _tot_all  = kdf["c_avoided"].sum()
        _pct      = _wval / max(_tot_all, 1) * 100
        _hrs_used = _sel_df["weight"].sum()

        kk1, kk2, kk3, kk4 = st.columns(4)
        with kk1:
            st.markdown(ui.render_kpi_card("Tickets Selected", f"{len(_sel_df):,}", f"of {len(kdf):,} total", "🎯", "#1B82EC"), unsafe_allow_html=True)
        with kk2:
            st.markdown(ui.render_kpi_card("Hours Used", f"{_hrs_used:,} hrs", f"of {_budget:,} hr budget", "⏱️", "#F5B225"), unsafe_allow_html=True)
        with kk3:
            st.markdown(ui.render_kpi_card("Value Captured", f"₱{_wval:,.0f}", "Avoided production liability", "💡", "#35A989"), unsafe_allow_html=True)
        with kk4:
            st.markdown(ui.render_kpi_card("% Exposure Covered", f"{_pct:.1f}%", f"of ₱{_tot_all:,.0f} total", "📊", "#29BBE3"), unsafe_allow_html=True)

        st.write("")
        col_tbl, col_curve = st.columns([3, 2])

        with col_tbl:
            st.markdown(f"**Optimal Inspection Set — {len(_sel_df)} tickets**")
            if len(_sel_df) > 0:
                st.dataframe(
                    _sel_df[["ticket_id","module","severity","title","weight","c_avoided"]]
                    .sort_values("c_avoided", ascending=False).reset_index(drop=True),
                    use_container_width=True, hide_index=True, height=340,
                    column_config={
                        "ticket_id":  st.column_config.TextColumn("Ticket"),
                        "module":     st.column_config.TextColumn("Module"),
                        "severity":   st.column_config.TextColumn("Severity"),
                        "title":      st.column_config.TextColumn("Title"),
                        "weight":     st.column_config.NumberColumn("Inspect Hrs", format="%d hrs"),
                        "c_avoided":  st.column_config.NumberColumn("Avoided Cost (₱)", format="₱%.0f"),
                    },
                )
            else:
                st.warning("No tickets fit within this budget. Increase sprint capacity.")

        with col_curve:
            st.markdown("**Efficiency Curve — CoPQ Coverage vs. Budget**")
            _samples = list(range(0, _budget + 1, max(1, _budget // 50)))
            if _budget not in _samples: _samples.append(_budget)
            _curve = pd.DataFrame({
                "Budget (hrs)": _samples,
                "Coverage (%)": [_wrow[min(c, _budget)] / max(_tot_all, 1) * 100 for c in _samples],
            })
            _fig_curve = go.Figure()
            _fig_curve.add_trace(go.Scatter(
                x=_curve["Budget (hrs)"], y=_curve["Coverage (%)"],
                mode="lines+markers", line=dict(color="#1B82EC", width=2), marker=dict(size=4),
                hovertemplate="Budget: %{x} hrs<br>Coverage: %{y:.1f}%<extra></extra>",
            ))
            _fig_curve.add_vline(x=_budget, line_dash="dash", line_color="#F16C69",
                                 annotation_text=f"{_pct:.1f}%", annotation_position="top left")
            _fig_curve.update_layout(title="Budget vs. CoPQ Coverage (%)", xaxis_title="QA Sprint Budget (hrs)",
                                     yaxis_title="Coverage (%)", yaxis=dict(range=[0, 105]))
            ui.format_plot(_fig_curve, height=340)
            st.plotly_chart(_fig_curve, use_container_width=True)

    # ── TAB C: Severity-Weighted Labor Model (original) ────────────────────────
    with tab_labor:
        st.markdown("#### Parametric Engineering Labor Cost Modeling")
        cfg_c1, cfg_c2, cfg_c3, cfg_c4, cfg_rate = st.columns(5)
        costs = {
            "Critical": cfg_c1.number_input("Critical (hrs)", value=8, min_value=1, key="c_c"),
            "Major":    cfg_c2.number_input("Major (hrs)",    value=4, min_value=1, key="c_mj"),
            "Minor":    cfg_c3.number_input("Minor (hrs)",    value=2, min_value=1, key="c_mn"),
            "Trivial":  cfg_c4.number_input("Trivial (hrs)",  value=1, min_value=1, key="c_t"),
            "Unknown":  1,
        }
        hourly_rate = cfg_rate.number_input("Hourly Rate (₱)", value=500, min_value=50, step=50, key="c_rate")
        calc = df.copy()
        calc["hours"]    = calc["severity"].map(costs).fillna(1)
        calc["cost_php"] = calc["hours"] * hourly_rate
        tot_h = calc["hours"].sum(); tot_c = calc["cost_php"].sum(); avg_c = tot_c / max(len(calc), 1)
        cm1, cm2, cm3, cm4 = st.columns(4)
        with cm1:
            st.markdown(ui.render_kpi_card("Total Developer Hours", f"{tot_h:,.0f} hrs", "Catalog triage burden", "⏱️", "#1B82EC"), unsafe_allow_html=True)
        with cm2:
            st.markdown(ui.render_kpi_card("Total Remediated Cost", f"₱{tot_c:,.0f}", f"@ ₱{hourly_rate:,}/hr blended", "💵", "#F16C69"), unsafe_allow_html=True)
        with cm3:
            st.markdown(ui.render_kpi_card("Average Defect Cost", f"₱{avg_c:,.0f}", "Blended unit cost", "🏷️", "#F5B225"), unsafe_allow_html=True)
        with cm4:
            st.markdown(ui.render_kpi_card("30% Early Catch ROI", f"₱{tot_c*0.3:,.0f}", "Shift-left QA savings", "💡", "#35A989"), unsafe_allow_html=True)
        st.write("")
        by_mod_cost = calc.groupby("module").agg(
            tickets=("ticket_id","count"), total_hours=("hours","sum"), total_cost=("cost_php","sum"),
        ).sort_values("total_cost", ascending=False).reset_index()
        fig_cost_mod = px.bar(
            by_mod_cost, x="module", y="total_cost",
            title="Remediation Cost by HRIS Subsystem (₱)",
            color="total_cost", color_continuous_scale=["#E8F2FD", "#1B82EC"],
            labels={"total_cost": "Cost (₱)", "module": "Module"},
            text=by_mod_cost["total_cost"].apply(lambda v: f"₱{v:,.0f}"),
        )
        fig_cost_mod.update_traces(textposition="outside")
        ui.format_plot(fig_cost_mod, height=360)
        st.plotly_chart(fig_cost_mod, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6: FINDINGS & ROADMAP
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "📋 Findings & Roadmap":
    f_bugs = df[df["type"] == "Bug"].copy()
    f_crit = f_bugs[f_bugs["severity"] == "Critical"]
    f_sev_stats = f_bugs.groupby("severity")["resolution_days"].agg(["mean", "median"])
    crit_mean = float(f_sev_stats.loc["Critical", "mean"]) if "Critical" in f_sev_stats.index else 0.0
    crit_med = float(f_sev_stats.loc["Critical", "median"]) if "Critical" in f_sev_stats.index else 0.0
    maj_mean = float(f_sev_stats.loc["Major", "mean"]) if "Major" in f_sev_stats.index else 0.0
    maj_med = float(f_sev_stats.loc["Major", "median"]) if "Major" in f_sev_stats.index else 0.0
    min_mean = float(f_sev_stats.loc["Minor", "mean"]) if "Minor" in f_sev_stats.index else 0.0
    min_med = float(f_sev_stats.loc["Minor", "median"]) if "Minor" in f_sev_stats.index else 0.0
    triv_mean = float(f_sev_stats.loc["Trivial", "mean"]) if "Trivial" in f_sev_stats.index else 0.0
    triv_med = float(f_sev_stats.loc["Trivial", "median"]) if "Trivial" in f_sev_stats.index else 0.0
    sla_gap = crit_med - maj_med

    f_mod_bugs = f_bugs["module"].value_counts()
    f_top3_mod_share = f_mod_bugs.head(3).sum() / max(len(f_bugs), 1) * 100
    f_top4_crit = f_crit["module"].value_counts().head(4)
    f_top4_crit_share = f_top4_crit.sum() / max(len(f_crit), 1) * 100
    f_mod_crit_rate = (f_crit["module"].value_counts() / f_mod_bugs * 100).dropna().sort_values(ascending=False)
    f_hr_mod = f_mod_crit_rate.index[0]
    f_hr_val = float(f_mod_crit_rate.iloc[0])

    f_crit_rc = f_crit["root_cause"].value_counts()
    f_rc1_name, f_rc1_pct = f_crit_rc.index[0], f_crit_rc.iloc[0] / max(len(f_crit), 1) * 100
    f_rc2_name, f_rc2_pct = f_crit_rc.index[1], f_crit_rc.iloc[1] / max(len(f_crit), 1) * 100

    f_slow_mods = f_bugs.groupby("module")["resolution_days"].mean().sort_values(ascending=False)
    slow1_m, slow1_d = f_slow_mods.index[0], float(f_slow_mods.iloc[0])
    slow2_m, slow2_d = f_slow_mods.index[1], float(f_slow_mods.iloc[1])

    f_missing_res = int(f_bugs["resolution_days"].isna().sum())
    f_narrative_rc = int((f_bugs["root_cause"].astype(str).str.len() > 40).sum())

    # ── Agroxa Mini-Stat Cards for Tab 6 ──
    kpi6_c = st.columns(4)
    with kpi6_c[0]:
        st.markdown(ui.render_kpi_card("Empirical Findings", "6 Documented", "F1 to F6 Live Telemetry", "🔍", "#1B82EC"), unsafe_allow_html=True)
    with kpi6_c[1]:
        st.markdown(ui.render_kpi_card("Critical SLA Lag", f"+{sla_gap:.1f} Days", f"Critical ({crit_med:.1f}d) vs Major ({maj_med:.1f}d)", "⏱️", "#F16C69"), unsafe_allow_html=True)
    with kpi6_c[2]:
        st.markdown(ui.render_kpi_card("Strategic Roadmap", "3 Phases", "Containment, Architecture, AI", "🎯", "#F5B225"), unsafe_allow_html=True)
    with kpi6_c[3]:
        st.markdown(ui.render_kpi_card("Target SLA Standard", "≤ 48 Hours", "Critical Resolution Mandate", "🛡️", "#35A989"), unsafe_allow_html=True)

    st.write("")

    f_sub1, f_sub2, f_sub3 = st.tabs([
        "🔍 Empirical Findings (F1–F6)",
        "🎯 Phased Action Roadmap",
        "📑 Proposed SLA Policy",
    ])

    with f_sub1:
        f_left, f_right = st.columns(2)
        with f_left:
            st.markdown(
                f"""
                <div class="content-card">
                    <span class="pill-badge" style="background:#E8F2FD; color:#1B82EC;">F1 · RISK CLUSTERING</span>
                    <h4 style="margin: 6px 0; color:#323A46;">Top Module & Critical Concentration</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        Top 3 bug modules (<b>{', '.join(f_mod_bugs.head(3).index.tolist())}</b>) account for <b>{f_top3_mod_share:.1f}% of bugs</b>, while the top 4 Critical modules (<b>{', '.join(f_top4_crit.index.tolist())}</b>) capture <b>{f_top4_crit_share:.1f}% of Critical defects</b>.
                        <i>{f_hr_mod}</i> has the highest Critical density at <b>{f_hr_val:.1f}%</b>.
                    </p>
                </div>
                <div class="content-card">
                    <span class="pill-badge" style="background:#FEECEB; color:#F16C69;">F3 · SLA DELAY</span>
                    <h4 style="margin: 6px 0; color:#323A46;">Critical Bugs Linger Longer than Lower Severities</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        Critical bugs average <b>{crit_mean:.1f} days</b> (median <b>{crit_med:.1f}d</b>) — nearly double Major (<b>{maj_mean:.1f}d</b>), Minor (<b>{min_mean:.1f}d</b>), and Trivial (<b>{triv_mean:.1f}d</b>) bugs due to cross-module coupling.
                    </p>
                </div>
                <div class="content-card">
                    <span class="pill-badge" style="background:#FEF7E9; color:#F5B225;">F5 · OUTLIER SUBSYSTEMS</span>
                    <h4 style="margin: 6px 0; color:#323A46;">{slow1_m} & {slow2_m} Delays</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        {slow1_m} (<b>{slow1_d:.1f} days</b> mean) and {slow2_m} (<b>{slow2_d:.1f} days</b> mean) exhibit the longest resolution lags across all 14 HRIS modules.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with f_right:
            st.markdown(
                f"""
                <div class="content-card">
                    <span class="pill-badge" style="background:#FEF7E9; color:#F5B225;">F2 · ROOT CAUSE BIFURCATION</span>
                    <h4 style="margin: 6px 0; color:#323A46;">Calculation Logic vs. Access Control</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        <b>{f_rc1_name}</b> generates <b>{f_rc1_pct:.1f}%</b> of Critical bugs, followed by <b>{f_rc2_name}</b> (<b>{f_rc2_pct:.1f}%</b>), indicating core statutory calculation and RBAC vulnerabilities.
                    </p>
                </div>
                <div class="content-card">
                    <span class="pill-badge" style="background:#FEECEB; color:#F16C69;">F4 · UNRESOLVED BACKLOG BURDEN</span>
                    <h4 style="margin: 6px 0; color:#323A46;">{len(backlog)} Unresolved Tickets ({len(backlog_bugs)} Bugs)</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        Active unresolved items include <b>{len(high_risk_backlog)} Critical bugs</b>. A formal deferral sign-off policy is required before leaving Critical tickets unresolved.
                    </p>
                </div>
                <div class="content-card">
                    <span class="pill-badge" style="background:#F2F4F7; color:#98A6AD;">F6 · METADATA QUALITY GAP</span>
                    <h4 style="margin: 6px 0; color:#323A46;">{f_missing_res} Missing Resolution Timestamps</h4>
                    <p style="font-size:0.87rem; color:#495057; line-height:1.5;">
                        {f_missing_res} bugs ({f_missing_res/len(f_bugs)*100:.1f}%) lack `resolution_days` timestamps, and {f_narrative_rc} bugs contain unstandardized narrative text in `root_cause`.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with f_sub2:
        st.markdown(
            f"""
            <div class="content-card" style="border-left: 4px solid #F16C69;">
                <h4 style="color:#F16C69; margin:0 0 6px 0;">🔴 Phase 1: Immediate Triage & Containment (Week 1)</h4>
                <ul style="font-size:0.88rem; color:#495057; line-height:1.6; margin-bottom:0;">
                    <li><b>R1:</b> Immediately triage and resolve the <b>{len(high_risk_backlog)} unresolved Critical bugs</b> in the active backlog.</li>
                    <li><b>R2:</b> Pre-position dedicated QA capacity for high-volume modules ({', '.join(f_mod_bugs.head(3).index.tolist())}).</li>
                </ul>
            </div>
            <div class="content-card" style="border-left: 4px solid #F5B225;">
                <h4 style="color:#F5B225; margin:0 0 6px 0;">🟡 Phase 2: Architectural Fixes & SLA Policy (Month 1)</h4>
                <ul style="font-size:0.88rem; color:#495057; line-height:1.6; margin-bottom:0;">
                    <li><b>R3:</b> Execute a targeted Logic/Calculation & RBAC security audit across Payroll, Leave, Attendance, and Settings & RBAC Management.</li>
                    <li><b>R4:</b> Enforce a mandatory 48-hour Critical SLA policy to eliminate the {crit_mean:.1f}-day resolution lag.</li>
                    <li><b>R5:</b> Designate Directly Responsible Individuals (DRIs) for {slow1_m} and {slow2_m}.</li>
                </ul>
            </div>
            <div class="content-card" style="border-left: 4px solid #35A989;">
                <h4 style="color:#35A989; margin:0 0 6px 0;">🟢 Phase 3: Machine Learning & Process Governance (Quarter 1)</h4>
                <ul style="font-size:0.88rem; color:#495057; line-height:1.6; margin-bottom:0;">
                    <li><b>R6:</b> Operationalize `risk_model.pkl` in ticket intake to auto-score incoming defects upon filing.</li>
                    <li><b>R7:</b> Enforce standardized `root_cause` categories and `resolution_days` closure fields.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with f_sub3:
        st.markdown(
            f"""
            | Severity Tier | Target Response SLA | Target Resolution SLA | Escalation Pathway | Historical Actual (Mean / Median) |
            |---|---|---|---|---|
            | 🔴 **Critical** | ≤ 2 Hours | ≤ 48 Hours (2 Days) | QA Lead & Module DRI | **{crit_mean:.1f}d / {crit_med:.1f}d (Deficit)** |
            | 🟠 **Major** | ≤ 1 Business Day | ≤ 5 Business Days | Module Tech Lead | {maj_mean:.1f}d / {maj_med:.1f}d |
            | 🔵 **Minor** | ≤ 2 Business Days | ≤ 10 Business Days | Sprint Planning Backlog | {min_mean:.1f}d / {min_med:.1f}d |
            | 🟢 **Trivial** | ≤ 3 Business Days | Next Release Cycle | Backlog Triage | {triv_mean:.1f}d / {triv_med:.1f}d |
            """
        )


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7: OPERATIONAL TRIAGE & INSPECTION
# ══════════════════════════════════════════════════════════════════════════════
elif selected_tab == "⚡ Triage & Inspection":
    flt1, flt2, flt3, flt4 = st.columns([2, 2, 2, 3])
    with flt1:
        tr_mods = ["All Modules"] + sorted(df["module"].unique().tolist())
        sel_tr_m = st.selectbox("Module", tr_mods, key="tr_m")
    with flt2:
        tr_sevs = ["All Severities"] + [s for s in ["Critical", "Major", "Minor", "Trivial", "Unknown"] if s in df["severity"].unique()]
        sel_tr_s = st.selectbox("Severity", tr_sevs, key="tr_s")
    with flt3:
        tr_stat_opts = ["All Statuses", "Unresolved Only (New / Wontfix)", "New Only", "Resolved Only (Verified)"]
        sel_tr_st = st.selectbox("Status", tr_stat_opts, key="tr_st")
    with flt4:
        tr_search = st.text_input("Search Title or Description", placeholder="e.g. 500, attendance, timeout...", key="tr_search")

    tr_df = df.copy()
    if sel_tr_m != "All Modules":
        tr_df = tr_df[tr_df["module"] == sel_tr_m]
    if sel_tr_s != "All Severities":
        tr_df = tr_df[tr_df["severity"] == sel_tr_s]
    if sel_tr_st == "Unresolved Only (New / Wontfix)":
        tr_df = tr_df[tr_df["is_resolved"] == 0] if "is_resolved" in tr_df.columns else tr_df[tr_df["status"].isin(["New", "Wontfix"])]
    elif sel_tr_st == "New Only":
        tr_df = tr_df[tr_df["status"] == "New"]
    elif sel_tr_st == "Resolved Only (Verified)":
        tr_df = tr_df[tr_df["is_resolved"] == 1] if "is_resolved" in tr_df.columns else tr_df[tr_df["status"] == "Verified"]
    if tr_search:
        m = (
            tr_df["title"].astype(str).str.contains(tr_search, case=False, na=False)
            | tr_df["description"].astype(str).str.contains(tr_search, case=False, na=False)
            | tr_df["ticket_id"].astype(str).str.contains(tr_search, case=False, na=False)
        )
        tr_df = tr_df[m]

    # ── Agroxa Mini-Stat Cards for Tab 7 ──
    tr_open_count = int((tr_df["is_resolved"] == 0).sum()) if "is_resolved" in tr_df.columns else int(tr_df["status"].isin(["New", "Wontfix"]).sum())
    tr_high_count = int(((tr_df["type"] == "Bug") & (tr_df["is_high_risk"] == 1)).sum()) if "is_high_risk" in tr_df.columns else int(tr_df["severity"].isin(["Critical"]).sum())
    tr_res_count = int((tr_df["is_resolved"] == 1).sum()) if "is_resolved" in tr_df.columns else int((tr_df["status"] == "Verified").sum())

    kpi7_c = st.columns(4)
    with kpi7_c[0]:
        st.markdown(ui.render_kpi_card("Filtered Records", f"{len(tr_df):,}", "Active search worklist", "⚡", "#1B82EC"), unsafe_allow_html=True)
    with kpi7_c[1]:
        st.markdown(ui.render_kpi_card("Unresolved Tickets", f"{tr_open_count:,}", "New or Wontfix", "⏳", "#F16C69" if tr_open_count > 0 else "#35A989"), unsafe_allow_html=True)
    with kpi7_c[2]:
        st.markdown(ui.render_kpi_card("High-Risk Filtered", f"{tr_high_count:,}", "Critical bug items", "🚨", "#F5B225" if tr_high_count > 0 else "#35A989"), unsafe_allow_html=True)
    with kpi7_c[3]:
        st.markdown(ui.render_kpi_card("Resolved / Verified", f"{tr_res_count:,}", "Verified complete", "✅", "#35A989"), unsafe_allow_html=True)

    st.write("")
    st.markdown(f"**Showing {len(tr_df)} ticket(s)** matching filter criteria")

    st.dataframe(
        tr_df[["ticket_id", "module", "severity", "type", "status", "root_cause", "resolution_days", "title"]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "ticket_id": st.column_config.TextColumn("Ticket ID", width="small"),
            "module": st.column_config.TextColumn("Module", width="small"),
            "severity": st.column_config.TextColumn("Severity", width="small"),
            "type": st.column_config.TextColumn("Type", width="small"),
            "status": st.column_config.TextColumn("Status", width="small"),
            "root_cause": st.column_config.TextColumn("Root Cause", width="medium"),
            "resolution_days": st.column_config.NumberColumn("Days", format="%.1f d", width="small"),
            "title": st.column_config.TextColumn("Title", width="large"),
        },
    )

    # ── Detail Inspector Card (No Expander) ───────────────────────────────────
    st.markdown(
        """
        <div class="content-card" style="margin-top: 14px; border-left: 4px solid #1B82EC;">
            <h4 style="margin: 0 0 10px 0; color:#323A46;">🔍 Full Ticket Log & Stack Trace Inspector</h4>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if len(tr_df) > 0:
        sel_tid = st.selectbox("Choose a Ticket to inspect details:", tr_df["ticket_id"].tolist(), key="inspect_sel")
        t_row = tr_df[tr_df["ticket_id"] == sel_tid].iloc[0]

        sev_badge = ui.get_severity_badge_html(str(t_row.get("severity", "Unknown")))
        st.markdown(
            f"""
            <div style="background:#FFFFFF; border:1px solid #E9ECEF; border-radius:4px; padding:16px 20px; box-shadow:0 0 13px 0 rgba(236,236,241,0.44); margin-bottom:14px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                    <div>
                        <span style="font-weight:700; font-size:1.05rem; color:#1B82EC;">{t_row.get('ticket_id')}</span>
                        <span style="margin: 0 8px; color:#CED4DA;">|</span>
                        <span style="font-weight:600; color:#323A46;">Module: {t_row.get('module')}</span>
                        <span style="margin: 0 8px; color:#CED4DA;">|</span>
                        <span>{sev_badge}</span>
                        <span style="margin: 0 8px; color:#CED4DA;">|</span>
                        <span style="font-size:0.85rem; color:#707070;">Status: <b>{t_row.get('status')}</b></span>
                    </div>
                </div>
                <div style="font-size:0.95rem; font-weight:600; color:#323A46; margin-bottom:10px;">
                    {t_row.get('title')}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("**Description / Error Trace:**")
        st.code(str(t_row.get("description", "No description recorded")), language="markdown")
    else:
        st.info("No tickets match current filters to inspect.")
