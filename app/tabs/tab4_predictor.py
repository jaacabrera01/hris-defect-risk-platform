import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from tabs.model_utils import load_model_bundle

# ---------------------------------------------------------------------------
# Module-specific simulator templates (realistic HRIS defect examples)
# ---------------------------------------------------------------------------
SIMULATOR_TEMPLATES = {
    "Payroll": {
        "title": "Payroll tax computation rounding error under BIR cutoff",
        "desc": "Withholding tax deduction differs by PHP 250 for employees with mid-month salary adjustments. BIR 2316 report discrepancy.",
    },
    "Attendance": {
        "title": "Overtime hours not reflected in attendance summary report",
        "desc": "Approved overtime entries logged via mobile punch are absent from the daily attendance summary. Affects payroll computation for field employees.",
    },
    "Employees": {
        "title": "Employee profile photo upload fails for files above 2 MB",
        "desc": "Uploading a JPG profile image larger than 2 MB returns HTTP 413 with no user-facing error message. File size limit not enforced at UI layer.",
    },
    "Leave Management": {
        "title": "Leave balance deduction applied twice on half-day approval",
        "desc": "When a half-day leave request is approved, the system deducts 1.0 day instead of 0.5 day from the employee's remaining balance. Affects DOLE-compliant SL/VL tracking.",
    },
    "Compliance": {
        "title": "SSS contribution table not updated for 2026 rate schedule",
        "desc": "Monthly SSS deductions are still computed using the 2024 contribution table. Employer share difference of PHP 150–300 per employee per month.",
    },
    "Authentication & Gateway": {
        "title": "Session token not invalidated after password reset",
        "desc": "Active JWT tokens remain valid for up to 24 hours after a forced password reset. Users who triggered the reset remain authenticated on other devices.",
    },
    "Settings & RBAC Management": {
        "title": "Role permission changes do not propagate until next login",
        "desc": "Revoking a module permission from a custom role takes effect only after the affected user logs out and back in. Active sessions retain stale permissions.",
    },
    "Expenses": {
        "title": "Duplicate expense reimbursement submitted on category mismatch",
        "desc": "Expense line items recategorized during approval workflow are re-submitted as new entries, creating duplicate reimbursement records in the finance export.",
    },
    "Performance": {
        "title": "KPI target score not saved when form has optional empty fields",
        "desc": "Submitting a performance review form with any optional field left blank causes the KPI target value to revert to 0 on save. Backend validation clears non-required numeric fields.",
    },
    "Users": {
        "title": "Bulk user deactivation skips accounts with pending approvals",
        "desc": "Running bulk deactivation from the admin panel skips user accounts that have at least one pending leave or expense approval, leaving them active without notification.",
    },
    "Audit Logs": {
        "title": "Audit log export truncated at 10,000 rows in CSV download",
        "desc": "Exporting audit logs for date ranges exceeding 10,000 entries silently truncates the CSV at row 10,000 with no warning. Pagination or streaming not implemented for exports.",
    },
    "Profile & Account Settings": {
        "title": "Two-factor authentication setup fails on iOS Safari 17",
        "desc": "The QR code for TOTP enrollment does not render on iOS Safari 17.x due to a Content Security Policy header blocking inline SVG. Affects ~18% of mobile users.",
    },
    "Dashboard": {
        "title": "Executive summary KPI cards display stale counts after filter change",
        "desc": "Applying a module filter from the native filter bar updates chart visuals but KPI summary cards retain the unfiltered totals until full page reload.",
    },
    "Documentation & Support": {
        "title": "Help article links return 404 after portal migration",
        "desc": "In-app contextual help links pointing to the legacy support portal return HTTP 404. Migration to the new knowledge base did not update embedded article IDs.",
    },
}

_DEFAULT_MODULE = "Payroll"


def _clear_result():
    """Clear any cached score when inputs change."""
    st.session_state.pop("sim_result", None)


def _load_sim_template():
    """on_change callback — loads template text and clears the previous score."""
    mod = st.session_state.get("sim_module", _DEFAULT_MODULE)
    tpl = SIMULATOR_TEMPLATES.get(mod, SIMULATOR_TEMPLATES[_DEFAULT_MODULE])
    st.session_state["sim_title"] = tpl["title"]
    st.session_state["sim_desc"] = tpl["desc"]
    _clear_result()


def render(df: pd.DataFrame):
    """
    Tab 4: Machine Learning Risk Predictor (Executive Corporate Intelligence Layout)
    Powered by the trained Weighted Random Forest pipeline in models/risk_model.pkl.
    """
    bundle = load_model_bundle()
    pipe = bundle.get("pipeline") if bundle else None
    threshold = 0.452  # t* = 45.2% as documented in manuscript (OOF F2 calibration)
    threshold_pct = round(threshold * 100, 1)
    metrics = bundle.get("metrics", {}) if bundle else {}
    cv_auc = metrics.get("cv_roc_auc", 0.9809)
    test_auc = 0.9906   # Manuscript Table 4.3: stratified held-out test ROC-AUC (authoritative)
    tuned_recall = metrics.get("tuned_recall", 0.962) * 100
    recall_20 = 96.2    # Manuscript Table 4.3: Recall@20% Effort = 96.2% (25/26 Critical bugs)
    necm_tuned = metrics.get("necm_tuned", 0.043)

    # Seed session state on first render only
    if "sim_module" not in st.session_state:
        st.session_state["sim_module"] = _DEFAULT_MODULE
    if "sim_title" not in st.session_state:
        tpl = SIMULATOR_TEMPLATES[st.session_state["sim_module"]]
        st.session_state["sim_title"] = tpl["title"]
        st.session_state["sim_desc"] = tpl["desc"]

    with st.container(border=True):
        st.markdown(
            f"""
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">Pre-Release Defect Risk Predictor</h3>
                </div>
                <span class="superset-pill pill-danger" style="font-size: 0.64rem;">Objective 2</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption(f"Uses a calibrated machine-learning model to score incoming bug reports. Tickets at or above the {threshold_pct:.1f}% risk threshold are flagged for review prior to release.")

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    c_form, c_result = st.columns([1, 1])

    with c_form:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Pre-Release Defect Risk Scoring Simulator</h4>", unsafe_allow_html=True)
        f1, f2 = st.columns([1, 1])
        with f1:
            modules = bundle.get("modules") if bundle and "modules" in bundle else (sorted(df["module"].dropna().unique().tolist()) if "module" in df.columns else list(SIMULATOR_TEMPLATES.keys()))
            if st.session_state["sim_module"] not in modules:
                st.session_state["sim_module"] = modules[0] if modules else _DEFAULT_MODULE
            st.selectbox(
                "HRIS Module:",
                modules,
                key="sim_module",
                on_change=_load_sim_template,
            )
        with f2:
            priorities = bundle.get("priorities") if bundle and "priorities" in bundle else ["High", "Medium", "Low"]
            st.selectbox("Intake Priority:", priorities, key="sim_priority", on_change=_clear_result)

        st.text_input("Defect Title / Summary:", key="sim_title", on_change=_clear_result)
        st.text_area("Detailed Description / Error Log:", key="sim_desc", height=70, on_change=_clear_result)

        clicked = st.button("Evaluate Defect Risk", type="primary", use_container_width=True)

        if clicked:
            if pipe is not None:
                sim_input = pd.DataFrame([{
                    "text": f"{st.session_state.sim_title} {st.session_state.sim_desc[:300]}",
                    "module": st.session_state.sim_module,
                    "priority": st.session_state.get('sim_priority', priorities[0]),
                }])
                prob = float(pipe.predict_proba(sim_input)[0, 1])
                st.session_state["sim_result"] = {"prob": prob}
            else:
                st.error("Trained model artifact not found at `models/risk_model.pkl`.")

    res = st.session_state.get("sim_result")

    with c_result:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Decision & Risk Probability</h4>", unsafe_allow_html=True)

        if res is None:
            st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
            st.info("Edit the ticket details and click **Evaluate Defect Risk** to score it.")
        else:
            prob = res["prob"]
            is_high_risk = prob >= threshold

            fig_gauge = go.Figure(go.Indicator(
                mode="gauge+number",
                value=round(prob * 100, 1),
                number={"suffix": "%", "font": {"size": 26}},
                title={"text": f"Risk Score &nbsp;·&nbsp; threshold t* = {threshold_pct:.1f}%", "font": {"size": 10, "color": "#64748B"}},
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
            fig_gauge.update_layout(height=180, margin=dict(t=30, b=5, l=15, r=15))
            st.plotly_chart(fig_gauge, use_container_width=True)

            if prob >= threshold:
                st.error(
                    f"**FLAGGED ({prob*100:.1f}% ≥ t* {threshold_pct:.1f}%) — [BLOCK RELEASE]** | "
                    "Requires QA sign-off before production release."
                )
            elif prob >= 0.10:
                st.warning(
                    f"**ELEVATED RISK ({prob*100:.1f}%) — [INVESTIGATE / VERIFY]** | "
                    f"Below cutoff t* = {threshold_pct:.1f}%. Route for targeted QA review and verification prior to release."
                )
            else:
                st.success(
                    f"**BELOW THRESHOLD ({prob*100:.1f}%) — [DEPLOY CLEAR]** | "
                    "Proceed with routine sprint triage."
                )
            st.caption(
                f"ROC-AUC {test_auc:.4f} (stratified held-out test) · "
                f"Catches {tuned_recall:.1f}% of Critical bugs at t* = {threshold_pct:.1f}% · "
                f"Captures {recall_20:.1f}% of Critical bugs within the top 20% of QA review effort. "
                f"t* = {threshold_pct:.1f}% is the evaluated decision cutoff; the 10% lower bound is a rule-based triage band."
            )
