import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from tabs.model_utils import load_model_bundle


def render(df: pd.DataFrame):
    """
    Tab 4: Machine Learning Risk Predictor (Executive Corporate Intelligence Layout)
    Powered by the trained Balanced Random Forest pipeline in models/risk_model.pkl.
    """
    bundle = load_model_bundle()
    pipe = bundle.get("pipeline") if bundle else None
    threshold = float(bundle.get("threshold", 0.29)) if bundle else 0.29
    threshold_pct = round(threshold * 100, 1)
    metrics = bundle.get("metrics", {}) if bundle else {}
    cv_auc = metrics.get("cv_roc_auc", 0.982)
    test_auc = metrics.get("test_roc_auc", 0.992)
    tuned_recall = metrics.get("tuned_recall", 0.962) * 100
    recall_20 = metrics.get("recall_20_effort", 1.0) * 100
    necm_tuned = metrics.get("necm_tuned", 0.046)

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">Pre-Release Defect Risk Predictor</h3>
                    <p class="superset-chart-subtitle" style="font-size: 0.70rem;">Scores incoming bug reports using historical HRIS patterns; tickets at or above the <b>{threshold_pct:.1f}%</b> risk cutoff are flagged before release.</p>
                </div>
                <span class="superset-pill pill-danger" style="font-size: 0.64rem;">Objective 2</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    c_form, c_result = st.columns([1, 1])

    with c_form:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Defect Intake Triage Simulator</h4>", unsafe_allow_html=True)
        f1, f2 = st.columns([1, 1])
        with f1:
            modules = bundle.get("modules") if bundle and "modules" in bundle else (sorted(df["module"].dropna().unique().tolist()) if "module" in df.columns else ["Attendance", "Payroll", "Employees"])
            selected_mod = st.selectbox("HRIS Module:", modules, index=modules.index("Payroll") if "Payroll" in modules else 0)
        with f2:
            priorities = bundle.get("priorities") if bundle and "priorities" in bundle else ["High", "Medium", "Low"]
            selected_prio = st.selectbox("Intake Priority:", priorities, index=0)

        ticket_title = st.text_input("Defect Title / Summary:", value="Payroll tax computation rounding error under BIR cutoff")
        ticket_desc = st.text_area(
            "Detailed Description / Error Log:",
            value="Withholding tax deduction differs by PHP 250 for employees with mid-month salary adjustments. BIR 2316 report discrepancy.",
            height=70
        )
        st.button("Evaluate Defect Risk", type="primary", use_container_width=True)

    if pipe is not None:
        sim_input = pd.DataFrame([{
            "text": f"{ticket_title} {ticket_desc[:300]}",
            "module": selected_mod,
            "priority": selected_prio,
        }])
        risk_prob = float(pipe.predict_proba(sim_input)[0, 1])
    else:
        st.error("Trained model artifact not found at `models/risk_model.pkl`.")
        risk_prob = 0.0

    is_high_risk = risk_prob >= threshold

    with c_result:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Decision & Risk Probability</h4>", unsafe_allow_html=True)
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=round(risk_prob * 100, 1),
            number={"suffix": "%", "font": {"size": 26}},
            gauge={
                "axis": {"range": [0, 100], "tickfont": {"size": 9}},
                "bar": {"color": "#E04355" if is_high_risk else "#45B880"},
                "steps": [
                    {"range": [0, 10.0], "color": "#DCFCE7"},
                    {"range": [10.0, threshold_pct], "color": "#FEEBC8"},
                    {"range": [threshold_pct, 100], "color": "#FED7D7"}
                ],
                "threshold": {
                    "line": {"color": "black", "width": 3},
                    "thickness": 0.75,
                    "value": threshold_pct
                }
            }
        ))
        fig_gauge.update_layout(height=160, margin=dict(t=10, b=5, l=15, r=15))
        st.plotly_chart(fig_gauge, use_container_width=True)

        if risk_prob >= threshold:
            st.error(
                f"**HIGH RISK DEFECT ({risk_prob*100:.1f}%) — [BLOCK RELEASE]** | "
                f"Exceeds calibrated cutoff t* = {threshold_pct:.1f}%. Mandatory defect swarming required."
            )
        elif risk_prob >= 0.10:
            st.warning(
                f"**ELEVATED RISK DEFECT ({risk_prob*100:.1f}%) — [INVESTIGATE]** | "
                "Pipeline flags ticket for targeted regression audit before release."
            )
        else:
            st.success(
                f"**ROUTINE DEFECT ({risk_prob*100:.1f}%) — [DEPLOY CLEAR]** | "
                "Proceed with routine sprint triage."
            )
        st.caption(
            f"Model Accuracy: {test_auc*100:.1f}% test discrimination (ROC-AUC {test_auc:.3f}) · "
            f"Catches {tuned_recall:.1f}% of Critical bugs at the {threshold_pct:.1f}% cutoff · "
            f"Catches {recall_20:.1f}% of Critical bugs in the top 20% review queue."
        )
