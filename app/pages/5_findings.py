import streamlit as st
import pandas as pd
from pathlib import Path
import sys

# Add app directory to sys.path to import ui
sys.path.append(str(Path(__file__).parent.parent))
import ui

DATA_PATH = Path(__file__).parent.parent.parent / "dataset" / "defects_use this 1120206.xlsx"

st.set_page_config(
    page_title="Findings & Recommendations | Capstone",
    page_icon="📋",
    layout="wide",
)

@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["severity"]        = df["severity"].fillna("Unknown")
    df["module"]          = df["module"].fillna("Unknown")
    df["type"]            = df["type"].fillna("Unknown")
    df["status"]          = df["status"].fillna("Unknown")
    df["root_cause"]      = df["root_cause"].fillna("Unknown")
    df["resolution_days"] = pd.to_numeric(df["resolution_days"], errors="coerce")
    return df

df = load_data()
bugs = df[df["type"] == "Bug"]
high_risk = bugs[bugs["severity"].isin(["Blocker", "Critical"])]
open_statuses = {"Backlog", "Triaged", "In progress", "In Progress"}
backlog = df[df["status"].isin(open_statuses)]
backlog_high_risk = backlog[backlog["type"] == "Bug"][lambda x: x["severity"].isin(["Blocker", "Critical"])]
missing_rc = (bugs["root_cause"] == "Unknown").sum()

ui.render_capstone_header(
    title="Executive Findings & Strategic Roadmap",
    subtitle="Capstone Synthesis: Empirical Diagnosis, Root Cause Vulnerabilities, and Operational Action Plan",
    badge="STRATEGIC DELIVERABLE",
    icon="📋",
)
ui.render_sidebar(df=df, active_page="findings")

# ── Top KPIs ──────────────────────────────────────────────────────────────────
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown(ui.render_kpi_card("Total Tickets", f"{len(df):,}", "Scope analyzed", "📁", "#2563EB"), unsafe_allow_html=True)
with c2:
    st.markdown(ui.render_kpi_card("Defect Bugs", f"{len(bugs):,}", f"{len(bugs)/len(df)*100:.1f}% of total", "🐞", "#4F46E5"), unsafe_allow_html=True)
with c3:
    st.markdown(ui.render_kpi_card("High Risk (P1/P2)", f"{len(high_risk):,}", f"{len(high_risk)/len(bugs)*100:.1f}% of bugs", "🚨", "#DC2626"), unsafe_allow_html=True)
with c4:
    st.markdown(ui.render_kpi_card("High-Risk in Backlog", f"{len(backlog_high_risk)} tickets", "Unmitigated operational risk", "⚠️", "#EA580C"), unsafe_allow_html=True)
with c5:
    st.markdown(ui.render_kpi_card("Root Cause Gap", f"{missing_rc/len(bugs)*100:.0f}%", f"{missing_rc} bugs unclassified", "📉", "#64748B"), unsafe_allow_html=True)

st.write("")

# ── Findings & Recommendations Tabs ───────────────────────────────────────────
tab_findings, tab_recs, tab_sla = st.tabs([
    "🔍 Empirical Findings (F1 – F7)",
    "🎯 Strategic Recommendations Roadmap (R1 – R8)",
    "📑 Proposed Quality SLA Policy",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1: EMPIRICAL FINDINGS
# ══════════════════════════════════════════════════════════════════════════════
with tab_findings:
    st.markdown("### 🔍 Key Empirical Discoveries")

    col_f1, col_f2 = st.columns(2)

    with col_f1:
        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#DBEAFE; color:#1E40AF;">F1 · RISK CLUSTERING</span>
                <h4 style="margin: 8px 0;">Core Module Defect Concentration</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    <b>Employees</b> (102 tickets, 15 high-risk) and <b>Attendance</b> (90 tickets, 13 high-risk) account for
                    <b>62.5% of all defects</b> and <b>72% of all high-risk bugs</b>.
                </p>
                <div style="background:#F8FAFC; border-left:3px solid #3B82F6; padding:8px 12px; font-size:0.85rem; color:#475569;">
                    <b>Hidden Outlier:</b> <i>Positions</i> has only 3 tickets, but 2 are Blockers (67% high-risk rate). Low volume masks severe operational impact.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#FEE2E2; color:#991B1B;">F3 · SLA PARADOX</span>
                <h4 style="margin: 8px 0;">Critical Bugs Take Longer Than Blockers</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    Escalation response functions efficiently for Blockers (<b>1.4 days</b> avg resolution) but breaks down
                    for Critical severity defects:
                </p>
                <table style="width:100%; font-size:0.85rem; margin-bottom:8px; border-collapse:collapse;">
                    <tr style="border-bottom:1px solid #E2E8F0;"><th style="text-align:left; padding:4px;">Severity</th><th style="text-align:right; padding:4px;">Avg Days</th></tr>
                    <tr><td style="padding:4px;">Blocker</td><td style="text-align:right; padding:4px;">1.4 d</td></tr>
                    <tr><td style="padding:4px;">High</td><td style="text-align:right; padding:4px;">6.7 d</td></tr>
                    <tr style="background:#FEF2F2; font-weight:bold; color:#DC2626;"><td style="padding:4px;">Critical</td><td style="text-align:right; padding:4px;">7.9 d</td></tr>
                </table>
                <div style="background:#F8FAFC; border-left:3px solid #EF4444; padding:8px 12px; font-size:0.85rem; color:#475569;">
                    Critical defects take longer than High severity bugs, pointing to an absence of an enforced Critical SLA.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#FEF3C7; color:#92400E;">F5 · SUBSYSTEM DELAYS</span>
                <h4 style="margin: 8px 0;">Dashboard & Performance Resolution Delays</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    <b>Dashboard</b> (55.7 days avg) and <b>Performance</b> (52.5 days avg) are extreme statistical outliers
                    in resolution cycle time despite low overall ticket volume.
                </p>
                <div style="background:#F8FAFC; border-left:3px solid #D97706; padding:8px 12px; font-size:0.85rem; color:#475569;">
                    Indicates missing code ownership, unassigned Directly Responsible Individuals (DRIs), or cross-team dependency blocking.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#F1F5F9; color:#475569;">F7 · RELEASE SURGE</span>
                <h4 style="margin: 8px 0;">Cyclical Inflow Spikes in August & September</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    Activity surged from &lt;5 tickets/week in early July to a peak of <b>65 tickets</b> the week of August 2 (UAT cycle).
                    Filing is re-accelerating in September (<b>38 tickets/week</b>), signaling an impending release cycle.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_f2:
        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#FFEDD5; color:#9A3412;">F2 · ROOT CAUSE DYNAMICS</span>
                <h4 style="margin: 8px 0;">Server Error Drives Blockers; RBAC Drives Criticals</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    High-severity defects are bifurcated into two distinct systemic mechanisms:
                </p>
                <ul style="font-size:0.85rem; color:#334155; padding-left:18px; margin-bottom:8px; line-height:1.6;">
                    <li><b>Server Error (500s):</b> 17 Blockers (57% of all Blockers). Directly halts platform operation.</li>
                    <li><b>Permission / Access:</b> 8 Criticals (89% of all Criticals). Points to a structural flaw in RBAC, session management, or role assignment.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#FEE2E2; color:#991B1B;">F4 · BACKLOG VULNERABILITY</span>
                <h4 style="margin: 8px 0;">Active Backlog Retains Unresolved High-Risk Bugs</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    <b>52 tickets remain in Backlog / Triage</b>, including:
                </p>
                <ul style="font-size:0.85rem; color:#334155; padding-left:18px; margin-bottom:8px; line-height:1.6;">
                    <li><b>Blocker & Critical defects</b> lingering without active developer ownership.</li>
                    <li>15 High severity defects accumulating interest.</li>
                </ul>
                <div style="background:#F8FAFC; border-left:3px solid #EF4444; padding:8px 12px; font-size:0.85rem; color:#475569;">
                    Policy violation: No Blocker should sit in Backlog without an explicit sign-off.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="content-card">
                <span class="pill-badge" style="background:#F1F5F9; color:#475569;">F6 · DATA QUALITY GAP</span>
                <h4 style="margin: 8px 0;">Missing Root Cause on 25.7% of Defects</h4>
                <p style="color:#334155; font-size:0.9rem; line-height:1.5;">
                    <b>56 of 218 bugs (25.7%)</b> have no root cause recorded. Additionally, 55 resolved tickets lack
                    a <code>resolved_at</code> timestamp.
                </p>
                <div style="background:#F8FAFC; border-left:3px solid #94A3B8; padding:8px 12px; font-size:0.85rem; color:#475569;">
                    Incomplete ticket metadata degrades analytical precision and machine learning feature richness.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2: STRATEGIC RECOMMENDATIONS ROADMAP
# ══════════════════════════════════════════════════════════════════════════════
with tab_recs:
    st.markdown("### 🎯 Strategic Recommendations Roadmap")
    st.caption("Structured implementation sequence organized by urgency and return on investment.")

    phases = [
        ("🔴 Phase 1: Immediate Triage & Containment (Sprint 0 · Week 1)", [
            ("R1 — Escalate High-Risk Backlog Bugs",
             "Pull all unresolved Blocker and Critical tickets from Backlog into the active sprint. Enforce a zero-tolerance policy: no P1 ticket may enter Backlog without an explicit executive deferral."),
            ("R8 — Pre-Position QA Capacity for September Surge",
             "Re-accelerating defect velocity (38 tickets/week) signals an imminent release or regression phase. Pre-allocate dedicated testing capacity immediately."),
        ]),
        ("🟡 Phase 2: Architectural Fixes & SLA Enforcement (Month 1)", [
            ("R2 — Dedicated Regression Sprints on Employees & Attendance",
             "Allocate targeted test automation to Employees and Attendance modules. Target server-side uncaught exceptions to eliminate the largest source of Blockers."),
            ("R3 — Comprehensive RBAC & Security Audit",
             "Because 8 of 9 Critical defects trace to Permission/Access, conduct an end-to-end security architecture audit rather than patching individual route permissions."),
            ("R4 — Enforce a 48-Hour Critical Bug SLA",
             "Codify a strict SLA: Critical ≤ 2 business days. Provide automated alerting in Jira/Feedback-Hub to eliminate the current 7.9-day lag."),
            ("R6 — Assign DRIs for Outlier Modules",
             "Assign Directly Responsible Individuals (DRIs) to Dashboard and Performance modules to resolve ownership vacuums causing 55-day delays."),
        ]),
        ("🟢 Phase 3: Machine Learning & Process Quality (Quarter 1)", [
            ("R7 — Operationalize ML Intake Risk Scoring",
             "Embed `risk_model.pkl` into the ticket submission webhook to auto-tag high-risk defects upon creation, enabling triage bypass for high-confidence blockers."),
            ("R5 — Mandate Closure Metadata in Ticket Workflow",
             "Make `root_cause` and `resolution_category` required fields prior to ticket status transition to 'Verified' or 'Done'."),
        ]),
    ]

    for phase_title, items in phases:
        st.markdown(f"#### {phase_title}")
        for r_title, r_desc in items:
            with st.expander(f"📌 {r_title}"):
                st.markdown(r_desc)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: PROPOSED QUALITY SLA POLICY
# ══════════════════════════════════════════════════════════════════════════════
with tab_sla:
    st.markdown("### 📑 Proposed Enterprise QA & Defect SLA Policy")
    st.markdown(
        """
        Based on empirical findings from the 307-ticket dataset, the following service level agreement (SLA)
        matrix is proposed for immediate adoption:

        | Severity Tier | Initial Triage SLA | Target Resolution SLA | Escalation Pathway | Historical Actual |
        |---|---|---|---|---|
        | 🔴 **Blocker** | ≤ 2 Hours | ≤ 24 Hours (1 Day) | VP Engineering / On-Call Lead | 1.4 Days |
        | 🟠 **Critical** | ≤ 4 Hours | ≤ 48 Hours (2 Days) | QA Lead & Module DRI | **7.9 Days (Deficit)** |
        | 🟡 **High** | ≤ 1 Business Day | ≤ 5 Business Days | Module Tech Lead | 6.7 Days |
        | 🔵 **Medium** | ≤ 2 Business Days | ≤ 10 Business Days | Sprint Planning Backlog | 6.7 Days |
        | 🟢 **Low** | ≤ 3 Business Days | Next Release Cycle | Backlog Triage | 1.9 Days |

        #### Implementation Enablers:
        1. **Automated Webhook Alerts:** Connect the dashboard to Slack / Teams for automated alerts whenever a Blocker or Critical ticket is filed.
        2. **Predictive Pre-Triage:** Tickets scoring ≥70% on the ML Risk Model automatically trigger Critical SLA notifications.
        3. **Monthly Quality Reviews:** Track SLA compliance % and mean resolution days on this Capstone Dashboard.
        """
    )
