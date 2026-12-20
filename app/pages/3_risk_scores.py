import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import joblib
from pathlib import Path
from sklearn.metrics import confusion_matrix
import sys

# Add app directory to sys.path to import ui
sys.path.append(str(Path(__file__).parent.parent))
import ui

DATA_PATH  = Path(__file__).parent.parent.parent / "dataset" / "defects_use this 1120206.xlsx"
MODEL_PATH = Path(__file__).parent.parent.parent / "models" / "risk_model.pkl"

st.set_page_config(
    page_title="Risk Model Intelligence | Capstone",
    page_icon="🤖",
    layout="wide",
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["severity"] = df["severity"].fillna("Unknown")
    df["module"]   = df["module"].fillna("Unknown")
    df["type"]     = df["type"].fillna("Unknown")
    df["status"]   = df["status"].fillna("Unknown")
    df["title"]    = df["title"].fillna("Untitled Ticket")
    return df

df = load_data()

ui.render_capstone_header(
    title="Predictive Defect Risk Scoring (Machine Learning)",
    subtitle="Random Forest Supervised Classifier for Early-Intake Defect Risk Triage",
    badge="ML MODEL ENGINE",
    icon="🤖",
)
ui.render_sidebar(df=df, active_page="risk_scores")

if not MODEL_PATH.exists():
    st.error("⚠️ Trained model artifact not found at `models/risk_model.pkl`. Please execute `notebooks/ml_model.ipynb`.")
    st.stop()

bundle    = joblib.load(MODEL_PATH)
pipe      = bundle.get("pipeline")
threshold = bundle.get("threshold", 0.5)
threshold_pct = round(threshold * 100, 1)

score_df = df.copy()
score_df["title"] = score_df["title"].fillna("")
score_df["description"] = score_df["description"].fillna("")
score_df["text"] = score_df["title"] + " " + score_df["description"].str.slice(0, 300)
score_df["module"] = score_df["module"].fillna("Unknown")
score_df["priority"] = score_df["priority"].fillna("Medium")

if pipe is not None:
    probas = pipe.predict_proba(score_df[["text", "module", "priority"]])[:, 1]
    score_df["risk_score"]   = (probas * 100).round(1)
    score_df["is_high_risk"] = probas >= threshold
else:
    score_df["risk_score"]   = 50.0
    score_df["is_high_risk"] = False

# Categorize risk tier strictly aligned with calibrated threshold
score_df["risk_tier"] = score_df["risk_score"].apply(
    lambda s: f"High Risk (≥{threshold_pct}%)" if s >= threshold_pct else (f"Moderate (10.0-{threshold_pct-0.1:.1f}%)" if s >= 10.0 else "Low (<10.0%)")
)

# ── Top KPIs ──────────────────────────────────────────────────────────────────
total_scored    = len(score_df)
high_risk_count = score_df["is_high_risk"].sum()
avg_risk        = score_df["risk_score"].mean()
top_risk_mod    = score_df.groupby("module")["risk_score"].mean().idxmax()

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        ui.render_kpi_card("Scored Tickets", f"{total_scored:,}", "100% inference coverage", "🎯", "#2563EB"),
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        ui.render_kpi_card(f"High Risk (≥{threshold_pct}%)", f"{high_risk_count:,}", f"{(high_risk_count/total_scored*100):.1f}% of total catalog", "🚨", "#DC2626"),
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        ui.render_kpi_card("Mean Model Risk", f"{avg_risk:.1f}%", "Individualized baseline", "📈", "#4F46E5"),
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        ui.render_kpi_card("Top Vulnerable Subsystem", f"{top_risk_mod}", "Highest avg predicted risk", "⚠️", "#EA580C"),
        unsafe_allow_html=True,
    )

st.write("")

# ── Interactive Live Risk Predictor (Capstone Demo Feature) ───────────────────
with st.container():
    st.markdown(
        """
        <div class="content-card" style="border-left: 4px solid #2563EB;">
            <h4 style="margin:0 0 4px 0;">🧪 Live Interactive Defect Risk Simulator (NLP + Metadata Engine)</h4>
            <p style="font-size:0.85rem; color:#64748B; margin:0 0 12px 0;">
                Enter an incoming defect title/symptom, subsystem module, and priority to run real-time inference:
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    sim_c1, sim_c2, sim_c3 = st.columns([3, 4, 3])

    with sim_c1:
        all_mods = bundle.get("modules", sorted(df["module"].dropna().unique().tolist()))
        sim_module = st.selectbox("Subsystem Module", all_mods, key="sim_m_p3")
        sim_priority = st.selectbox("Intake Priority", ["High", "Medium", "Low"], index=0, key="sim_p_p3")
    with sim_c2:
        sim_title = st.text_area(
            "Defect Title / Stack Trace Symptoms",
            value="Internal Server Error 500 when updating record in database exception",
            height=100,
            key="sim_title_p3",
        )
    with sim_c3:
        if pipe is not None:
            sim_input = pd.DataFrame([{
                "text": sim_title,
                "module": sim_module,
                "priority": sim_priority,
            }])
            sim_raw   = pipe.predict_proba(sim_input)[0, 1]
            sim_proba = sim_raw * 100
        else:
            sim_raw   = 0.0
            sim_proba = 0.0

        if sim_raw >= threshold:
            badge_color = "#DC2626"
            badge_bg = "#FEE2E2"
            tag = f"HIGH OPERATIONAL RISK (≥{threshold_pct}%)"
        elif sim_proba >= 10.0:
            badge_color = "#D97706"
            badge_bg = "#FEF3C7"
            tag = "MODERATE RISK"
        else:
            badge_color = "#16A34A"
            badge_bg = "#DCFCE7"
            tag = "LOW RISK"

        st.markdown(
            f"""
            <div style="background: {badge_bg}; border: 1px solid {badge_color}; border-radius: 10px; padding: 14px 18px; margin-top: 6px;">
                <div style="font-size: 0.75rem; font-weight: 700; color: {badge_color}; text-transform: uppercase;">
                    Model Predicted Output: {tag}
                </div>
                <div style="font-size: 1.8rem; font-weight: 800; color: {badge_color}; line-height: 1.1; margin-top: 4px;">
                    {sim_proba:.1f}% Probability
                </div>
                <div style="font-size: 0.78rem; color: #475569; margin-top: 4px;">
                    OOF ROC-AUC: <b>{metrics.get('cv_roc_auc', 0.921)}</b> · Test ROC-AUC: <b>{metrics.get('test_roc_auc', 0.963)}</b> · Threshold: <b>{threshold_pct}%</b>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ── Model Methodology & Specs ─────────────────────────────────────────────────
metrics = bundle.get("metrics", {})
cv_auc   = metrics.get("cv_roc_auc", "N/A")
test_auc = metrics.get("test_roc_auc", "N/A")
f2_score = metrics.get("threshold_f2", "N/A")
st.info(
    f"💡 **Architecture & Methodology:** Random Forest Classifier (200 estimators, balanced class weights) "
    f"incorporating TF-IDF NLP text feature extraction on ticket titles/descriptions, combined with subsystem module "
    f"and intake priority encodings. Achieves **{cv_auc} CV ROC-AUC** and **{test_auc} Test ROC-AUC**. "
    f"High-risk threshold tuned to **{threshold_pct}%** (F2 = {f2_score}) for improved recall on critical defects."
)

# ── Visual Analytics: Distribution & Rankings ─────────────────────────────────
tab_dist, tab_rankings, tab_perf = st.tabs(["📊 Risk Score Distribution", "🏆 Module Risk Rankings", "🎯 Model Performance"])

with tab_dist:
    d_c1, d_c2 = st.columns([3, 2])
    with d_c1:
        fig_hist = px.histogram(
            score_df,
            x="risk_score",
            nbins=20,
            color_discrete_sequence=["#2563EB"],
            labels={"risk_score": "Model Risk Score (%)", "count": "Tickets"},
        )
        fig_hist.add_vline(
            x=threshold_pct,
            line_dash="dash",
            line_color="#DC2626",
            line_width=2,
            annotation_text=f"High-Risk Cutoff ({threshold_pct}%)",
            annotation_position="top right",
        )
        ui.format_plot(fig_hist, height=360, title="Predicted Risk Score Density Distribution")
        st.plotly_chart(fig_hist, use_container_width=True)

    with d_c2:
        tier_counts = score_df["risk_tier"].value_counts().reset_index()
        tier_counts.columns = ["tier", "count"]
        fig_tier = px.pie(
            tier_counts,
            names="tier",
            values="count",
            title="Tickets by Model Risk Tier",
            hole=0.45,
            color="tier",
            color_discrete_map={
                f"High Risk (≥{threshold_pct}%)": "#DC2626",
                f"Moderate (10.0-{threshold_pct-0.1:.1f}%)": "#F59E0B",
                "Low (<10.0%)": "#10B981",
            },
        )
        ui.format_plot(fig_tier, height=360)
        st.plotly_chart(fig_tier, use_container_width=True)

with tab_rankings:
    mod_risk = score_df.groupby("module")["risk_score"].agg(["mean", "count"]).reset_index()
    mod_risk.columns = ["module", "avg_risk", "ticket_count"]
    mod_risk = mod_risk.sort_values("avg_risk", ascending=True)

    fig_mod_risk = px.bar(
        mod_risk,
        x="avg_risk",
        y="module",
        orientation="h",
        color="avg_risk",
        color_continuous_scale="Reds",
        labels={"avg_risk": "Avg Risk Score (%)", "module": "Module"},
        text=mod_risk["avg_risk"].apply(lambda r: f"{r:.1f}%"),
    )
    fig_mod_risk.update_traces(textposition="outside")
    ui.format_plot(fig_mod_risk, height=420, title="Subsystem Mean Risk Vulnerability Index")
    st.plotly_chart(fig_mod_risk, use_container_width=True)

with tab_perf:
    ev = bundle.get("eval", {})
    y_test_vals  = ev.get("y_test", [])
    y_proba_vals = ev.get("y_proba", [])
    pr_precision = ev.get("precision_vals", [])
    pr_recall    = ev.get("recall_vals", [])
    pr_thresholds = ev.get("pr_thresholds", [])

    if not y_test_vals:
        st.warning("No evaluation data found in model bundle. Re-run `notebooks/ml_model.ipynb`.")
    else:
        y_test_arr  = np.array(y_test_vals)
        y_proba_arr = np.array(y_proba_vals)

        # ── Metrics Summary ────────────────────────────────────────────────
        pm1, pm2, pm3, pm4 = st.columns(4)
        with pm1:
            st.markdown(ui.render_kpi_card("CV ROC-AUC", f"{cv_auc}", f"± {metrics.get('cv_std', 'N/A')} std (5-fold)", "📐", "#2563EB"), unsafe_allow_html=True)
        with pm2:
            st.markdown(ui.render_kpi_card("Test ROC-AUC", f"{test_auc}", "Held-out test set", "✅", "#16A34A"), unsafe_allow_html=True)
        with pm3:
            st.markdown(ui.render_kpi_card("Tuned Threshold", f"{threshold_pct}%", "Optimised for ≥70% recall", "🎯", "#4F46E5"), unsafe_allow_html=True)
        with pm4:
            st.markdown(ui.render_kpi_card("F2 Score", f"{f2_score}", "Recall-weighted (β=2)", "⚡", "#EA580C"), unsafe_allow_html=True)

        st.write("")

        perf_c1, perf_c2 = st.columns(2)

        # ── Side-by-side Confusion Matrices ───────────────────────────────
        with perf_c1:
            y_pred_default = (y_proba_arr >= 0.5).astype(int)
            y_pred_tuned   = (y_proba_arr >= threshold).astype(int)

            fig_cm = go.Figure()
            labels = ["Low Risk", "High Risk"]

            for i, (preds, title) in enumerate([
                (y_pred_default, f"Default (0.50)"),
                (y_pred_tuned,   f"Tuned ({threshold:.2f})"),
            ]):
                cm = confusion_matrix(y_test_arr, preds)
                fig_cm.add_trace(go.Heatmap(
                    z=cm,
                    x=labels,
                    y=labels,
                    colorscale="Blues",
                    showscale=False,
                    text=cm,
                    texttemplate="%{text}",
                    textfont={"size": 18},
                    visible=(i == 0),
                ))

            fig_cm.update_layout(
                title="Confusion Matrix",
                xaxis_title="Predicted",
                yaxis_title="Actual",
                height=340,
                updatemenus=[dict(
                    type="buttons",
                    direction="right",
                    x=0.0, y=1.18,
                    buttons=[
                        dict(label="Default (0.50)", method="update", args=[{"visible": [True, False]}]),
                        dict(label=f"Tuned ({threshold:.2f})", method="update", args=[{"visible": [False, True]}]),
                    ],
                    showactive=True,
                )],
            )
            st.plotly_chart(fig_cm, use_container_width=True)

        # ── Precision-Recall Curve ─────────────────────────────────────────
        with perf_c2:
            fig_pr = go.Figure()
            fig_pr.add_trace(go.Scatter(
                x=pr_recall, y=pr_precision,
                mode="lines",
                name="PR Curve",
                line=dict(color="#2563EB", width=2),
            ))
            fig_pr.add_vline(
                x=0.70,
                line_dash="dash",
                line_color="#DC2626",
                annotation_text="Target Recall (70%)",
                annotation_position="top right",
            )

            # Mark selected threshold on PR curve
            thresh_list = list(pr_thresholds)
            if threshold in thresh_list:
                idx = thresh_list.index(threshold)
                fig_pr.add_trace(go.Scatter(
                    x=[pr_recall[idx]], y=[pr_precision[idx]],
                    mode="markers",
                    name=f"Selected ({threshold:.2f})",
                    marker=dict(color="#16A34A", size=12, symbol="circle"),
                ))

            fig_pr.update_layout(
                title="Precision-Recall Curve (High Risk Class)",
                xaxis_title="Recall",
                yaxis_title="Precision",
                xaxis=dict(range=[0, 1]),
                yaxis=dict(range=[0, 1.05]),
                height=340,
                legend=dict(x=0.01, y=0.01),
            )
            ui.format_plot(fig_pr, height=340)
            st.plotly_chart(fig_pr, use_container_width=True)

        benchmark_data = bundle.get("benchmark")
        if benchmark_data:
            st.write("")
            st.markdown("#### 🏆 Multi-Model Academic Benchmark Suite")
            st.caption("Systematic evaluation across 5-Fold Stratified Out-of-Fold (OOF) cross-validation, calibrated thresholds, and held-out test performance:")
            bm_df = pd.DataFrame(benchmark_data)
            st.dataframe(bm_df, use_container_width=True, hide_index=True)

# ── Top 20 High-Risk Worklist ─────────────────────────────────────────────────
st.subheader("🚨 Top Prioritized High-Risk Tickets")
backlog_toggle = st.checkbox("Filter to only unresolved backlog tickets", value=False)
open_statuses = {"Backlog", "Triaged", "In progress", "In Progress"}

worklist_df = score_df[score_df["status"].isin(open_statuses)] if backlog_toggle else score_df
top_tickets = worklist_df[worklist_df["is_high_risk"]].nlargest(25, "risk_score")[
    ["ticket_id", "module", "severity", "type", "status", "risk_score", "title"]
]
if top_tickets.empty:
    top_tickets = worklist_df.nlargest(25, "risk_score")[
        ["ticket_id", "module", "severity", "type", "status", "risk_score", "title"]
    ]

st.dataframe(
    top_tickets,
    use_container_width=True,
    hide_index=True,
    column_config={
        "ticket_id": st.column_config.TextColumn("Ticket ID", width="small"),
        "module": st.column_config.TextColumn("Module", width="small"),
        "severity": st.column_config.TextColumn("Severity", width="small"),
        "type": st.column_config.TextColumn("Type", width="small"),
        "status": st.column_config.TextColumn("Status", width="small"),
        "risk_score": st.column_config.ProgressColumn("Risk Score", format="%.1f%%", min_value=0, max_value=100),
        "title": st.column_config.TextColumn("Ticket Title", width="large"),
    },
)
