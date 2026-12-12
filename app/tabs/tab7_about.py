import streamlit as st
import pandas as pd
from tabs.model_utils import load_model_bundle


def render(df: pd.DataFrame):
    """
    Tab 7: About & Research Methodology (Executive Corporate Intelligence Layout)
    Dynamically reflects dataset counts and calibrated threshold from models/risk_model.pkl.
    """
    bundle = load_model_bundle()
    threshold_pct = 29.0  # t* = 29.0% as documented in manuscript (OOF F2 calibration)
    n_total = len(df)
    n_bugs = int((df["type"] == "Bug").sum()) if "type" in df.columns else n_total
    n_mods = int(df["module"].nunique()) if "module" in df.columns else 14

    with st.container(border=True):
        st.markdown(
            """
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">About This Research & Methodological Architecture</h3>
                </div>
                <span class="superset-pill pill-info" style="font-size: 0.64rem;">Mapúa University SGS</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption("Enterprise quality engineering intelligence applying machine learning, NLP, and cost-of-quality optimization to prevent defect escapes.")

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    c1, c2 = st.columns([1, 1])

    with c1:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Academic Profile & Research Focus</h4>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="superset-card" style="font-size:0.75rem; line-height:1.4; color:#2D3748;">
                <b>Mapúa University · School of Graduate Studies · Master of Business Analytics (MBAN 700)</b><br>
                <i>Preventing the Cost of Broken Systems: A Machine Learning Framework for Identifying High-Risk Defects Before Production Release in Enterprise HRIS Applications</i><br>
                <span style="color:#64748B; font-size:0.70rem;">Telemetry Scope: {n_total:,} tickets ({n_bugs:,} bugs) across {n_mods} HRIS modules.</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Core Capstone Objectives (OMCR)</h4>", unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="superset-card" style="font-size:0.73rem; line-height:1.4; color:#4A5568;">
                <b>1. Objective 1 (Hotspots & Turnaround):</b> Pinpoint which of the {n_mods} HRIS modules generate the most bugs and why Critical bugs take longer to fix.<br>
                <b>2. Objective 2 (AI Risk Screening):</b> Score incoming bug reports at a {threshold_pct:.1f}% risk cutoff to catch Critical defects before release.<br>
                <b>3. Objective 3 (Cost & Sprint Planning):</b> Estimate early vs. post-release bug costs (including Philippine statutory penalties) and select the highest-value sprint fixes.<br>
                <b>4. Objective 4 (Release Gate):</b> Screen open tickets with clear, auditable risk drivers before production deployment.
            </div>
            """,
            unsafe_allow_html=True
        )

    with c2:
        st.markdown("<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Societal Impact & Compliance</h4>", unsafe_allow_html=True)
        st.markdown(
            """
            <div class="superset-card" style="background: #F7FAFC;">
                <b style="color: #00008B; font-size:0.78rem;">UN SDG 8 (Target 8.2) & SDG 9 (Targets 9.4 & 9.5)</b><br>
                <span style="color: #4A5568; font-size:0.72rem; line-height:1.35;">
                Enhancing enterprise economic productivity and technological upgrading while safeguarding timely worker statutory compensation.
                </span>
            </div>
            <div class="superset-card" style="background: #F7FAFC;">
                <b style="color: #45B880; font-size:0.78rem;">RA 10173 & Anonymity Compliance</b><br>
                <span style="color: #4A5568; font-size:0.72rem; line-height:1.35;">
                Telemetry has been cryptographically anonymized and scrubbed of client identifiers in compliance with the Philippine Data Privacy Act of 2012.
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # Official 14-Module HRIS Inventory
    with st.container(border=True):
        st.markdown(
            "<h4 class='superset-chart-title' style='margin:0 0 4px 0;'>Official HRIS Application Scope — 14 Functional Modules</h4>",
            unsafe_allow_html=True
        )
        st.markdown(
            "<p style='font-size:0.70rem; color:#64748B; margin:0 0 6px 0;'>Complete module inventory as defined in the system architecture. All 14 modules are covered by this platform's defect telemetry.</p>",
            unsafe_allow_html=True
        )

        MODULE_INVENTORY = [
            ("1",  "Dashboard",                    2,  "Executive workforce metrics, headcount stats, pending approvals, attendance feed"),
            ("2",  "Employees",                    5,  "Workforce directory, onboarding wizard, departments, positions, geographies"),
            ("3",  "Attendance",                   13, "Time-log audit, daily status, shift management, overtime, correction requests"),
            ("4",  "Leave Management",             7,  "Leave requests, balances, approvals, leave types, holiday calendar"),
            ("5",  "Payroll",                      4,  "Pay periods, cutoff settings, timesheet reports, biometric import"),
            ("6",  "Performance",                  3,  "Individual/team appraisals, KPI scoring, review cycle configuration"),
            ("7",  "Expenses",                     5,  "Expense claims, submission, reimbursements, approval queue & history"),
            ("8",  "Users",                        3,  "User account administration, provisioning, credential management"),
            ("9",  "Settings & RBAC Management",   8,  "RBAC roles, permissions, assignments, audit trail, backup & export"),
            ("10", "Compliance",                   5,  "Policies, DSAR intake/queue, ISMS document library (RA 10173)"),
            ("11", "Audit Logs",                   1,  "Centralized telemetry: user actions, IP addresses, timestamps, model mutations"),
            ("12", "Documentation & Support",      2,  "User guides, operational SOPs, FAQ knowledge base"),
            ("13", "Profile & Account Settings",   3,  "Personal profile, password management, regional preferences"),
            ("14", "Authentication & Gateway",     3,  "Login, SSO (Microsoft Entra ID), session management, policy acknowledgment"),
        ]

        total_submodules = sum(s for _, _, s, _ in MODULE_INVENTORY)
        cols_inv = st.columns(2)
        for i, (num, name, subs, desc) in enumerate(MODULE_INVENTORY):
            with cols_inv[i % 2]:
                st.markdown(
                    f"""
                    <div class="superset-card" style="margin-bottom:4px; padding:6px 10px;">
                        <div style="display:flex; justify-content:space-between; align-items:baseline;">
                            <span style="font-size:0.76rem; font-weight:600; color:#1E293B;">{num}. {name}</span>
                            <span class="superset-pill pill-neutral" style="font-size:0.60rem;">{subs} sub-modules</span>
                        </div>
                        <div style="font-size:0.68rem; color:#64748B; margin-top:2px; line-height:1.3;">{desc}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        st.markdown(
            f"<div style='font-size:0.70rem; color:#64748B; margin-top:4px;'>Total: <b>14 modules</b> · <b>{total_submodules} sub-modules</b> · Full HRIS lifecycle coverage from workforce onboarding to statutory compliance.</div>",
            unsafe_allow_html=True
        )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # Threats to Validity
    with st.container(border=True):
        st.markdown(
            """
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h4 class="superset-chart-title" style="font-size: 0.88rem;">Threats to Validity</h4>
                </div>
                <span class="superset-pill pill-warning" style="font-size: 0.64rem;">Research Limitations</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption("Acknowledged limitations and boundary conditions of the research design.")

        v1, v2 = st.columns(2)

        with v1:
            st.markdown(
                """
                <div class="superset-card" style="font-size:0.73rem; line-height:1.5; color:#4A5568;">
                    <b style="color:#1E293B;">Internal Validity</b><br>
                    The target label <i>is_high_risk</i> is derived from the Critical severity classification assigned during organizational triage. Results are therefore dependent on the consistency and accuracy of historical triage practices within the source organization.
                </div>
                <div class="superset-card" style="font-size:0.73rem; line-height:1.5; color:#4A5568;">
                    <b style="color:#1E293B;">Construct Validity</b><br>
                    High-risk defects are operationalized as Critical-severity defects. Alternative operationalizations — such as defects causing production downtime, financial penalties, or regulatory non-compliance — may yield different classification boundaries and model behavior.
                </div>
                """,
                unsafe_allow_html=True
            )

        with v2:
            st.markdown(
                """
                <div class="superset-card" style="font-size:0.73rem; line-height:1.5; color:#4A5568;">
                    <b style="color:#1E293B;">External Validity</b><br>
                    The dataset originates from a single enterprise HRIS application. Generalizability to other software domains — such as e-commerce, banking, or healthcare systems — has not been validated. Cross-project and cross-organization replication is recommended before broader deployment.
                </div>
                <div class="superset-card" style="font-size:0.73rem; line-height:1.5; color:#4A5568;">
                    <b style="color:#1E293B;">Future Work</b><br>
                    (1) Multi-level risk prediction beyond binary classification. (2) Cross-project and cross-organization validation studies. (3) Integration of real-time defect telemetry streams. (4) Incorporation of multi-organization datasets to improve generalizability.
                </div>
                """,
                unsafe_allow_html=True
            )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)
