import streamlit as st
import pandas as pd
import plotly.express as px

SEVERITY_ORDER = ["Critical", "Major", "Minor", "Trivial"]

# Official module list from module.md — source of truth for the HRIS application
OFFICIAL_MODULES = [
    "Dashboard",
    "Employees",
    "Attendance",
    "Leave Management",
    "Payroll",
    "Performance",
    "Expenses",
    "Users",
    "Settings & RBAC Management",
    "Compliance",
    "Audit Logs",
    "Documentation & Support",
    "Profile & Account Settings",
    "Authentication & Gateway",
]


def render(df: pd.DataFrame):
    """
    Tab 2: Module Hotspots & EDA (Apache Superset Design System)
    Features card-level header utilities and in-cell progress data grids.
    Fits in single screen view without scrolling.
    """
    bug_only_df = df[df["type"] == "Bug"] if "type" in df.columns else df
    top3_counts = bug_only_df["module"].value_counts().head(3) if "module" in bug_only_df.columns else pd.Series(dtype=int)
    top3_share = (top3_counts.sum() / max(len(bug_only_df), 1)) * 100
    top3_names = ", ".join(f"<b>{m}</b>" for m in top3_counts.index.tolist()) if len(top3_counts) > 0 else "<b>Attendance</b>, <b>Settings & RBAC Management</b>, <b>Leave Management</b>"
    crit_med = bug_only_df[bug_only_df["severity"] == "Critical"]["resolution_days"].dropna().median() if "resolution_days" in bug_only_df.columns else 8.7
    maj_med = bug_only_df[bug_only_df["severity"] == "Major"]["resolution_days"].dropna().median() if "resolution_days" in bug_only_df.columns else 4.6

    # 1. Superset Executive Summary Card Banner
    with st.container(border=True):
        st.markdown(
            f"""
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">Module Hotspots & Turnaround Overview</h3>
                    <p class="superset-chart-subtitle" style="font-size: 0.70rem;">Pinpointing which HRIS modules generate the most bugs and take the longest to fix across {df['module'].nunique() if 'module' in df.columns else 14} modules.</p>
                </div>
                <span class="superset-pill pill-danger" style="font-size: 0.64rem;">Objective 1</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        s1, s2 = st.columns(2)
        with s1:
            st.markdown(
                f"""
                <div style="font-size: 0.74rem; line-height: 1.35; color: #334155;">
                • <b>Top 3 Bug Hotspots:</b> {top3_names} account for <b>{top3_share:.1f}%</b> of all reported bugs.<br>
                • <b>High-Risk Features:</b> Timekeeping, user permissions, and leave/payroll rules drive the most recurring issues.
                </div>
                """,
                unsafe_allow_html=True
            )
        with s2:
            st.markdown(
                f"""
                <div style="font-size: 0.74rem; line-height: 1.35; color: #334155;">
                • <b>Critical Turnaround Gap:</b> <code>Critical</code> bugs take a median of <b>{crit_med:.1f} days</b> to fix vs. <b>{maj_med:.1f} days</b> for <code>Major</code> bugs.<br>
                • <b>Why It Takes Longer:</b> Payroll calculations depend on attendance and leave approvals, requiring multi-team testing.
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # 2. Row 1: Module Density Pareto Chart (Left) + Submodule Vulnerability Chart (Right)
    col_mod, col_sub = st.columns([1, 1])

    with col_mod:
        with st.container(border=True):
            st.markdown(
                """
                <div class="superset-chart-header" style="margin-bottom: 2px;">
                    <div>
                        <h4 class="superset-chart-title">Defect Density & Pareto Volume Across Modules</h4>
                        <p class="superset-chart-subtitle" style="font-size: 0.68rem;">Cross-module catalog frequency sorted by functional bug density</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            if "module" in df.columns:
                mod_counts = df["module"].value_counts().reset_index()
                mod_counts.columns = ["Module", "Ticket Count"]

                fig_mod = px.bar(
                    mod_counts,
                    x="Module",
                    y="Ticket Count",
                    text="Ticket Count",
                    color="Ticket Count",
                    color_continuous_scale=["#BAE6FD", "#1FA8C9", "#1A365D"]
                )
                fig_mod.update_traces(
                    textposition="outside",
                    marker_line_color="#E2E8F0",
                    marker_line_width=1
                )
                fig_mod.add_annotation(
                    text=f"Top 3 bug modules account for {top3_share:.1f}% of bugs",
                    xref="paper", yref="paper", x=0.99, y=0.95, xanchor="right",
                    showarrow=False, font=dict(size=10, color="#64748B")
                )
                fig_mod.update_layout(
                    xaxis_tickangle=-35,
                    height=310,
                    margin=dict(t=15, b=35, l=5, r=5),
                    coloraxis_showscale=False,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(title="", showgrid=False, tickfont=dict(size=8)),
                    yaxis=dict(title="", showgrid=True, gridcolor="#EDF2F7", tickfont=dict(size=8))
                )
                st.plotly_chart(fig_mod, use_container_width=True, config={"displayModeBar": False})

    with col_sub:
        with st.container(border=True):
            st.markdown(
                """
                <div class="superset-chart-header" style="margin-bottom: 2px;">
                    <div>
                        <h4 class="superset-chart-title">Feature-Level Defect Concentration</h4>
                        <p class="superset-chart-subtitle" style="font-size: 0.68rem;">Select a module then a feature area to see its severity composition</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Cascading Module > Submodule dropdowns
            sc1, sc2 = st.columns(2)
            with sc1:
                mod_opts = ["All Modules"] + OFFICIAL_MODULES
                selected_mod = st.selectbox(
                    "Module",
                    mod_opts,
                    key="tab2_sub_mod_select",
                    label_visibility="collapsed"
                )
            with sc2:
                if selected_mod != "All Modules" and "submodule" in bug_only_df.columns:
                    chart_sub_opts = ["All Submodules"] + sorted(
                        bug_only_df[bug_only_df["module"] == selected_mod]["submodule"].dropna().unique().tolist()
                    )
                else:
                    chart_sub_opts = ["All Submodules"]

                current_chart_sub = st.session_state.get("tab2_sub_sub_select", "All Submodules")
                chart_sub_idx = chart_sub_opts.index(current_chart_sub) if current_chart_sub in chart_sub_opts else 0

                selected_sub = st.selectbox(
                    "Submodule",
                    chart_sub_opts,
                    index=chart_sub_idx,
                    key="tab2_sub_sub_select",
                    label_visibility="collapsed",
                    disabled=(selected_mod == "All Modules")
                )

            if "submodule" in bug_only_df.columns and "module" in bug_only_df.columns and len(bug_only_df) > 0:
                sub_df = bug_only_df.dropna(subset=["module", "submodule"]).copy()

                if selected_mod != "All Modules" and selected_sub != "All Submodules":
                    # Option A: pivot to severity breakdown for the selected submodule
                    sev_df = sub_df[
                        (sub_df["module"] == selected_mod) &
                        (sub_df["submodule"] == selected_sub)
                    ]
                    sev_counts = sev_df["severity"].value_counts().reindex(SEVERITY_ORDER).dropna().reset_index()
                    sev_counts.columns = ["Severity", "Count"]
                    sev_color_map = {
                        "Critical": "#E04355",
                        "Major":    "#FF7F44",
                        "Minor":    "#3182CE",
                        "Trivial":  "#45B880",
                    }
                    fig_sub = px.bar(
                        sev_counts,
                        y="Severity",
                        x="Count",
                        orientation="h",
                        color="Severity",
                        color_discrete_map=sev_color_map,
                        text="Count"
                    )
                    fig_sub.update_traces(
                        textposition="outside",
                        marker_line_color="#E2E8F0",
                        marker_line_width=1,
                        showlegend=False
                    )
                    fig_sub.add_annotation(
                        text=f"{selected_mod} > {selected_sub}",
                        xref="paper", yref="paper", x=0.99, y=0.04, xanchor="right",
                        showarrow=False, font=dict(size=9, color="#64748B")
                    )
                else:
                    # Default: top 6 submodules by count
                    sub_df["Label"] = sub_df["module"] + " > " + sub_df["submodule"]
                    if selected_mod != "All Modules":
                        sub_df = sub_df[sub_df["module"] == selected_mod]
                    sub_counts = sub_df["Label"].value_counts().head(6).reset_index()
                    sub_counts.columns = ["Label", "Count"]

                    fig_sub = px.bar(
                        sub_counts,
                        y="Label",
                        x="Count",
                        orientation="h",
                        color="Count",
                        color_continuous_scale=["#BAE6FD", "#1FA8C9", "#1A365D"],
                        text="Count"
                    )
                    fig_sub.update_traces(
                        textposition="outside",
                        marker_line_color="#E2E8F0",
                        marker_line_width=1
                    )

                fig_sub.update_layout(
                    yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=8), title=""),
                    xaxis=dict(showgrid=True, gridcolor="#EDF2F7", tickfont=dict(size=8), title="Count"),
                    height=260,
                    margin=dict(t=5, b=5, l=5, r=5),
                    coloraxis_showscale=False,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)"
                )
                st.plotly_chart(fig_sub, use_container_width=True, config={"displayModeBar": False})
            else:
                st.info("No submodule data available.")

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # 3. Row 2: SLA Paradox Table (Left) + Defect Detail Inspection Table (Right)
    col_sla, col_detail = st.columns([1, 1])

    with col_sla:
        with st.container(border=True):
            st.markdown(
                """
                <div class="superset-chart-header" style="margin-bottom: 4px;">
                    <div>
                        <h4 class="superset-chart-title">Resolution Time by Severity</h4>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption(f"Critical bugs take {crit_med:.1f}d median vs {maj_med:.1f}d for Major — fixes span linked modules.")

            bug_data = df[df["type"] == "Bug"] if "type" in df.columns else df
            if "severity" in bug_data.columns and "resolution_days" in bug_data.columns:
                valid_res = bug_data.dropna(subset=["resolution_days", "severity"]).copy()
                valid_res = valid_res[valid_res["resolution_days"] >= 0]
                if len(valid_res) > 0:
                    sla_summary = valid_res.groupby("severity")["resolution_days"].agg(["count", "mean", "median"]).reset_index()
                    sla_summary.columns = ["Severity", "Bugs", "Mean Days", "Median Days"]
                    sla_summary["Mean Days"] = sla_summary["Mean Days"].round(1)
                    sla_summary["Median Days"] = sla_summary["Median Days"].round(1)

                    sev_order = ["Critical", "Major", "Minor", "Trivial"]
                    sla_summary["rank"] = sla_summary["Severity"].map(lambda x: sev_order.index(x) if x in sev_order else 99)
                    sla_summary = sla_summary.sort_values("rank").drop(columns=["rank"])

                    st.dataframe(
                        sla_summary,
                        use_container_width=True,
                        hide_index=True,
                        height=min(38 + len(sla_summary) * 35, 165),
                        column_config={
                            "Severity": st.column_config.TextColumn("Severity Tier"),
                            "Bugs": st.column_config.NumberColumn("Verified Bugs", format="%d"),
                            "Mean Days": st.column_config.NumberColumn("Mean (d)", format="%.1f d"),
                            "Median Days": st.column_config.ProgressColumn(
                                "Median Cycle (d)",
                                help="Empirical median days to resolve ticket",
                                format="%.1f d",
                                min_value=0,
                                max_value=12
                            ),
                        }
                    )

                    # Companion bar chart — median resolution days by severity
                    sev_color_sla = {
                        "Critical": "#E04355",
                        "Major":    "#FF7F44",
                        "Minor":    "#3182CE",
                        "Trivial":  "#45B880",
                    }
                    fig_sla_bar = px.bar(
                        sla_summary,
                        x="Median Days",
                        y="Severity",
                        orientation="h",
                        color="Severity",
                        color_discrete_map=sev_color_sla,
                        text="Median Days"
                    )
                    fig_sla_bar.update_traces(
                        textposition="outside",
                        texttemplate="%{x:.1f}d",
                        marker_line_color="#E2E8F0",
                        marker_line_width=1,
                        showlegend=False
                    )
                    fig_sla_bar.update_layout(
                        yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=8), title=""),
                        xaxis=dict(showgrid=True, gridcolor="#EDF2F7", tickfont=dict(size=8), title="Median Days"),
                        height=160,
                        margin=dict(t=5, b=20, l=5, r=30),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)"
                    )
                    st.plotly_chart(fig_sla_bar, use_container_width=True, config={"displayModeBar": False})

    with col_detail:
        with st.container(border=True):
            st.markdown(
                """
                <div class="superset-chart-header" style="margin-bottom: 2px;">
                    <div>
                        <h4 class="superset-chart-title">Defect Detail Inspection</h4>
                        <p class="superset-chart-subtitle" style="font-size: 0.68rem;">Select a module then a submodule to drill into specific defect records</p>
                    </div>
                    <span class="superset-pill pill-neutral" style="font-size: 0.64rem;">Bug Records</span>
                </div>
                """,
                unsafe_allow_html=True
            )

            # Cascading Module > Submodule filter
            df1, df2 = st.columns(2)
            with df1:
                drill_mod = st.selectbox(
                    "Module",
                    ["All Modules"] + OFFICIAL_MODULES,
                    key="tab2_detail_mod",
                    label_visibility="collapsed",
                    placeholder="All Modules"
                )
            with df2:
                if drill_mod != "All Modules" and "submodule" in bug_only_df.columns:
                    sub_opts = ["All Submodules"] + sorted(
                        bug_only_df[bug_only_df["module"] == drill_mod]["submodule"].dropna().unique().tolist()
                    )
                else:
                    sub_opts = ["All Submodules"]

                # Reset submodule selection when module changes
                current_sub = st.session_state.get("tab2_detail_sub", "All Submodules")
                sub_idx = sub_opts.index(current_sub) if current_sub in sub_opts else 0

                drill_sub = st.selectbox(
                    "Submodule",
                    sub_opts,
                    index=sub_idx,
                    key="tab2_detail_sub",
                    label_visibility="collapsed",
                    disabled=(drill_mod == "All Modules")
                )

            # Apply filters
            detail_df = bug_only_df.copy()
            if drill_mod != "All Modules" and "module" in detail_df.columns:
                detail_df = detail_df[detail_df["module"] == drill_mod]
            if drill_sub != "All Submodules" and "submodule" in detail_df.columns:
                detail_df = detail_df[detail_df["submodule"] == drill_sub]

            st.markdown(
                f"<div style='font-size:0.68rem; color:#64748B; margin-bottom:4px;'>Showing <b>{len(detail_df):,}</b> of <b>{len(bug_only_df):,}</b> bug records</div>",
                unsafe_allow_html=True
            )

            preview_cols = [c for c in ["ticket_id", "module", "submodule", "severity", "status", "resolution_days", "title"] if c in detail_df.columns]
            _detail_slice = detail_df[preview_cols].head(40)
            st.dataframe(
                _detail_slice,
                use_container_width=True,
                hide_index=True,
                height=min(38 + len(_detail_slice) * 35, 245),
                column_config={
                    "ticket_id": st.column_config.TextColumn("Ticket ID"),
                    "module": st.column_config.TextColumn("Module"),
                    "submodule": st.column_config.TextColumn("Submodule"),
                    "severity": st.column_config.TextColumn("Severity"),
                    "status": st.column_config.TextColumn("Status"),
                    "resolution_days": st.column_config.NumberColumn("Resolution", format="%.1f d"),
                    "title": st.column_config.TextColumn("Summary / Description"),
                }
            )
