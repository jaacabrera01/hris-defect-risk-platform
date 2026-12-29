import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from tabs.model_utils import load_model_bundle


def _format_feature_name(raw_name: str) -> str:
    if raw_name.startswith("cat__"):
        clean = raw_name.replace("cat__", "", 1)
        if "_" in clean:
            col, val = clean.split("_", 1)
            return f"{col.title()} == {val}"
        return clean
    if raw_name.startswith("text__"):
        return f"Text Token: '{raw_name.replace('text__', '', 1)}'"
    return raw_name


def render(df: pd.DataFrame):
    """
    Tab 6: Pre-Release Gate & Feature Attribution Audit (Apache Superset Design System)
    Uses the trained Weighted Random Forest pipeline (models/risk_model.pkl) to gate unresolved tickets.
    """
    bundle = load_model_bundle()
    pipe = bundle.get("pipeline") if bundle else None
    threshold = 0.452  # t* = 45.2% as documented in manuscript (OOF F2 calibration)
    threshold_pct = round(threshold * 100, 1)
    elevated_floor = 0.10

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">Pre-Release Quality Gate & Risk Drivers</h3>
                </div>
                <span class="superset-pill pill-danger" style="font-size: 0.64rem;">Objective 4</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption(f"Screens all open tickets against the {threshold_pct:.1f}% calibrated risk cutoff; auditable risk-driver explanations powered by TreeSHAP.")

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # Top 3 Tier Governance Scorecards
    g1, g2, g3 = st.columns(3)
    with g1:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">Tier 1: High Risk</span>
                    <span class="superset-pill pill-danger" style="font-size: 0.64rem;">Gate Active</span>
                </div>
                <div class="superset-kpi-value" style="color: #E04355; font-size: 1.40rem; line-height: 1.1;">[BLOCK RELEASE]</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Risk Score &ge; {threshold_pct:.1f}% (Must Fix)</div>
                """,
                unsafe_allow_html=True
            )
    with g2:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">Tier 2: Elevated Risk</span>
                    <span class="superset-pill pill-warning" style="font-size: 0.64rem;">Review</span>
                </div>
                <div class="superset-kpi-value" style="color: #FF7F44; font-size: 1.40rem; line-height: 1.1;">[INVESTIGATE / VERIFY]</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Risk Score 10.0% - {threshold_pct:.1f}% (QA Review)</div>
                """,
                unsafe_allow_html=True
            )
    with g3:
        with st.container(border=True):
            st.markdown(
                """
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">Tier 3: Low Risk</span>
                    <span class="superset-pill pill-success" style="font-size: 0.64rem;">Clear</span>
                </div>
                <div class="superset-kpi-value" style="color: #45B880; font-size: 1.40rem; line-height: 1.1;">[PASS: DEPLOY CLEAR]</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Risk Score &lt; 10.0% (Safe to Release)</div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    c_tbl, c_shap = st.columns([1, 1])

    with c_tbl:
        with st.container(border=True, height=435):
            open_mask = (df["is_resolved"] == 0) if "is_resolved" in df.columns else (df["status"] != "Verified")
            bug_mask = (df["type"] == "Bug") if "type" in df.columns else pd.Series(True, index=df.index)
            combined_mask = open_mask & bug_mask
            backlog_df = df[combined_mask].copy() if combined_mask.any() else df.head(30).copy()

            if pipe is not None and len(backlog_df) > 0:
                score_in = pd.DataFrame({
                    "text": backlog_df.get("title", pd.Series("", index=backlog_df.index)).fillna("") + " " + backlog_df.get("description", pd.Series("", index=backlog_df.index)).fillna("").astype(str).str.slice(0, 300),
                    "module": backlog_df.get("module", pd.Series("Unknown", index=backlog_df.index)).fillna("Unknown"),
                    "priority": backlog_df.get("priority", pd.Series("Medium", index=backlog_df.index)).fillna("Medium"),
                })
                backlog_df["Risk Score"] = pipe.predict_proba(score_in)[:, 1]
            else:
                backlog_df["Risk Score"] = 0.0

            backlog_df["Gate Decision"] = backlog_df["Risk Score"].apply(
                lambda r: "[BLOCK RELEASE]" if r >= threshold else ("[INVESTIGATE / VERIFY]" if r >= elevated_floor else "[PASS: DEPLOY CLEAR]")
            )
            backlog_df = backlog_df.sort_values("Risk Score", ascending=False)
            blocked_n = int((backlog_df["Risk Score"] >= threshold).sum())

            st.markdown(
                f"""
                <div class="superset-chart-header" style="margin-bottom: 4px;">
                    <div>
                        <h4 class="superset-chart-title">Open Ticket Release Audit ({len(backlog_df)} Open · {blocked_n} Blocked)</h4>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption(f"Screens {len(backlog_df)} open tickets at the {threshold_pct:.1f}% risk cutoff — {blocked_n} flagged to block release")

            id_col = "ticket_id" if "ticket_id" in backlog_df.columns else "key"
            sub_col = "submodule" if "submodule" in backlog_df.columns else "sub_module"
            show_cols = [c for c in [id_col, "module", sub_col, "severity", "Risk Score", "Gate Decision"] if c in backlog_df.columns]

            _gate_slice = backlog_df[show_cols].head(20)
            st.dataframe(
                _gate_slice,
                use_container_width=True,
                hide_index=True,
                height=min(38 + len(_gate_slice) * 35, 280),
                column_config={
                    id_col: st.column_config.TextColumn("Ticket ID"),
                    "module": st.column_config.TextColumn("Module"),
                    sub_col: st.column_config.TextColumn("Submodule"),
                    "severity": st.column_config.TextColumn("Severity"),
                    "Risk Score": st.column_config.ProgressColumn(
                        "Risk Score",
                        help=f"Calibrated P(High-Risk | X). Gate triggers at t* >= {threshold_pct:.1f}%",
                        format="%.1f%%",
                        min_value=0.0,
                        max_value=1.0
                    ),
                    "Gate Decision": st.column_config.TextColumn("Gate Decision"),
                }
            )

    with c_shap:
        with st.container(border=True, height=435):
            st.markdown(
                """
                <div class="superset-chart-header">
                    <div>
                        <h4 class="superset-chart-title">Top Risk Drivers</h4>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption("Top 10 Global TreeSHAP Predictors (Mean |φ_j|, probability margin scale) — intake priority and bug-text keywords drive the highest risk signal (Table 4.8; computed on n=1,131 verified bugs via shap.TreeExplainer).")

            # Precomputed global TreeSHAP mean |φ_j| values — manuscript Table 4.8
            # (shap.TreeExplainer applied to champion WRF on n=1,131 verified bugs)
            _SHAP_TOP10 = [
                ("Priority: High (Intake)",       0.0202),
                ("Text Token: 'reproduce'",        0.0105),
                ("Text Token: 'steps'",            0.0075),
                ("Text Token: 'steps reproduce'",  0.0074),
                ("Text Token: 'route'",            0.0069),
                ("Text Token: 'log'",              0.0064),
                ("Priority: Medium (Intake)",      0.0064),
                ("Text Token: 'index'",            0.0064),
                ("Text Token: 'log enterprise'",   0.0051),
                ("Text Token: 'index component'",  0.0049),
            ]
            shap_data = pd.DataFrame(_SHAP_TOP10, columns=["Feature", "Mean |φ_j|"])

            fig_shap = px.bar(
                shap_data,
                x="Mean |φ_j|",
                y="Feature",
                orientation="h",
                color="Mean |φ_j|",
                color_continuous_scale=["#FEE2E2", "#E04355", "#9B2C2C"]
            )
            fig_shap.update_traces(
                marker_line_color="#E2E8F0",
                marker_line_width=1
            )
            fig_shap.add_annotation(
                text="Top drivers: intake priority & keywords in bug text",
                xref="paper", yref="paper", x=0.99, y=0.04, xanchor="right",
                showarrow=False, font=dict(size=9.5, color="#64748B")
            )
            fig_shap.update_layout(
                yaxis=dict(autorange="reversed", showgrid=False, tickfont=dict(size=8)),
                xaxis=dict(showgrid=True, gridcolor="#EDF2F7", tickfont=dict(size=8),
                           title=dict(text="Mean |φ_j| (Probability Margin)", font=dict(size=8))),
                height=260,
                margin=dict(t=5, b=15, l=5, r=5),
                coloraxis_showscale=False,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            st.plotly_chart(fig_shap, use_container_width=True, config={"displayModeBar": False})
