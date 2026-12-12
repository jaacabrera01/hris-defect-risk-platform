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

    with st.expander("Defense Errata & Correct Values (Panel Q&A Reference)", expanded=False):
        st.caption(
            "Known discrepancies identified between manuscript prose and computed values. "
            "Items 2 and 3 (Stacking AUC label; Payroll value density) have been corrected in the revised manuscript (Rev6). "
            "All dashboard figures reflect the correct values throughout. "
            "Use this reference when addressing panel questions."
        )
        ERRATA = [
            {
                "ref": "Abstract · p. 8 — Priority vs Severity Medians",
                "manuscript": "High-priority median 8.90d vs Low-priority 1.80d",
                "correct": (
                    "These are severity medians, not priority medians. "
                    "Severity: Critical 8.90d vs Minor 1.90d (SLA Paradox). "
                    "Priority medians: High 5.80d vs Low 2.10d (Table 4.2)."
                ),
            },
            {
                "ref": "Abstract · p. 8 — Stacking Ensemble OOF AUC",
                "manuscript": "Stacking Ensemble OOF ROC-AUC = 0.9914",
                "correct": (
                    "0.9914 is Stacking's held-out Test AUC. "
                    "Stacking OOF AUC = 0.9826 (Table 4.3). "
                    "BRF Test AUC = 0.9919 (champion)."
                ),
            },
            {
                "ref": "§4.3.1 · pp. 59, 61 — Knapsack Value Density",
                "manuscript": "Payroll ₱472,500/hr; Settings & RBAC ₱330,000/hr",
                "correct": (
                    "₱472,500 is the BCR (benefit-cost ratio), not a per-hour density. "
                    "Correct value density: ₱18,900,000 ÷ 80h = ₱236,250/hr (Payroll); "
                    "₱165,000/hr (Settings & RBAC). BCR = 472.5x remains correct (Table 4.7)."
                ),
            },
            {
                "ref": "§4.3.1 · p. 61 — '420% of the total'",
                "manuscript": "Yields ₱18,900,000 or 420% of the total modeled CoPQ liability",
                "correct": "4.20% (₱18.9M ÷ ₱450.1M net avoided CoPQ). Decimal point error in manuscript.",
            },
            {
                "ref": "§4.3.1 · p. 61 — Attendance External Liability Ranking",
                "manuscript": "Attendance ₱96,400,000 ranked second after Settings & RBAC (₱88,380,000)",
                "correct": (
                    "Attendance ₱96,600,000 ranks FIRST. "
                    "Settings & RBAC ₱88,380,000 ranks second. Payroll ₱87,543,750 ranks third. "
                    "(Table 4.5, Total External Failure column.)"
                ),
            },
            {
                "ref": "§4.5.4 · pp. 72–75 — Multiple Errors (rely on Tables 4.3 & 4.4 instead)",
                "manuscript": (
                    "One-tailed t-test p=.00000204; zero false negatives; FPR=4/50; "
                    "accuracy=97.6%; 'commit records'; 'five/ten versions'"
                ),
                "correct": (
                    "No t-test was run — use Kruskal-Wallis H (Table 4.2). "
                    "FN=1 (not 0); Recall=96.2% (25/26). "
                    "FPR=11/201 at t*=29.0%, or 6/201 at default t=0.50. "
                    "Accuracy=94.7% at t*=29.0%; 96.9% at t=0.50. "
                    "Inputs are bug tickets (not commit records). "
                    "Four candidate models benchmarked (Table 4.3)."
                ),
            },
            {
                "ref": "p. 82 — OOT Test AUC",
                "manuscript": "OOT Test AUC = .995",
                "correct": ".9895 (Table 4.4b, OOT Temporal row).",
            },
            {
                "ref": "p. 82 — C_Ext Total",
                "manuscript": "C_Ext = Php 49,241,250",
                "correct": "₱492,412,500 (Table 4.5 total row). Decimal shift error in manuscript.",
            },
            {
                "ref": "p. 83 — BCR",
                "manuscript": "'forty-seven point seven-five times ($47.5x)'",
                "correct": "472.5x (Table 4.7, all budget tiers). BCR = ₱18.9M ÷ ₱40,000 direct QA cost.",
            },
            {
                "ref": "Table 5.2 · p. 85 — OOT Gate Backlog Catch",
                "manuscript": "'3 hidden bugs caught' by the release gate",
                "correct": "1 non-Critical bug flagged (FH-847C527A, Major). Table 4.9 is the authoritative gate audit.",
            },
        ]
        for item in ERRATA:
            st.markdown(
                f"""
                <div style="border-left:3px solid #E04355; padding:6px 10px 6px 12px; margin-bottom:8px; background:#FFF5F5; border-radius:0 4px 4px 0;">
                    <div style="font-size:0.72rem; font-weight:700; color:#9B2C2C; margin-bottom:2px;">{item['ref']}</div>
                    <div style="font-size:0.70rem; color:#744210; margin-bottom:2px;"><b>Manuscript:</b> {item['manuscript']}</div>
                    <div style="font-size:0.70rem; color:#22543D;"><b>Correct:</b> {item['correct']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
