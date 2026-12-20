import streamlit as st
import pandas as pd
import numpy as np

# Calibrated Agile SaaS Shift-Left Multipliers (1:4:15) & Severity-Weighted Escape Rates
# Grounded in Boehm (1981) shift-left principle, calibrated to modern SaaS (Krasner, 2022; Tunkel & Herbold, 2022)
BOEHM_PREVENTION = 1
BOEHM_STAGING = 4
BOEHM_PRODUCTION = 15
HOURLY_RATE = 500  # PHP per hour

ESCAPE_RATE = {
    "Critical": 0.20,
    "Major": 0.10,
    "Minor": 0.05,
    "Trivial": 0.02,
    "Unknown": 0.05,
}
STAT_ELIGIBLE_SEVERITIES = {"Critical", "Major"}

DOMAIN_MULT = {
    "Payroll": 3.5,
    "Settings & RBAC Management": 3.0,
    "Compliance": 3.0,
    "Authentication & Gateway": 3.0,
    "Employees": 2.5,
    "Attendance": 2.0,
    "Leave Management": 2.0,
    "Audit Logs": 2.0,
    "Users": 2.0,
    "Expenses": 1.5,
    "Performance": 1.5,
    "Profile & Account Settings": 1.5,
    "Dashboard": 1.0,
    "Documentation & Support": 1.0,
}
DEFAULT_MULT = 1.0

STATUTORY_PENALTIES = {
    "bir": {"name": "BIR 25% Surcharge", "rate": 0.25, "modules": ["Payroll"]},
    # RA 10173 covers all modules that store or process personal data:
    # Settings & RBAC (access control), Employees (PII), Users (credentials),
    # Compliance (DSAR/DPO), Authentication & Gateway (SSO/session), Profile & Account Settings, Audit Logs
    "dpa": {"name": "RA 10173 DPA 15%", "rate": 0.15, "modules": ["Settings & RBAC Management", "Employees", "Users", "Compliance", "Authentication & Gateway", "Profile & Account Settings", "Audit Logs"]},
    "sss": {"name": "SSS/PhilHealth 10%", "rate": 0.10, "modules": ["Payroll"]},
    # DOLE Labor Code covers wage/leave modules + RBAC/Employees (labor records) + Performance (PD 442 Art. standards)
    "dole": {"name": "DOLE 5%", "rate": 0.05, "modules": ["Payroll", "Attendance", "Leave Management", "Settings & RBAC Management", "Employees", "Performance"]},
    # BSP Circular / electronic settlement reversal reserve — Payroll & Expenses
    "settlement": {"name": "BSP Settlement 5%", "rate": 0.05, "modules": ["Payroll", "Expenses"]},
}

INSPECT_HRS = {
    "Critical": 4,
    "Major": 2,
    "Minor": 1,
    "Trivial": 1,
    "Unknown": 1,
}

BASE_FIX_HRS = {
    "Critical": 8,
    "Major": 4,
    "Minor": 2,
    "Trivial": 1,
    "Unknown": 1,
}


def knapsack_01(weights: np.ndarray, values: np.ndarray, capacity: int):
    """Exact 0/1 Knapsack dynamic programming solver."""
    n = len(weights)
    dp = np.zeros((n + 1, capacity + 1), dtype=np.float64)
    for i in range(1, n + 1):
        w = int(weights[i - 1])
        v = float(values[i - 1])
        dp[i] = dp[i - 1].copy()
        if w <= capacity:
            dp[i, w:] = np.maximum(
                dp[i - 1, w:],
                dp[i - 1, :capacity + 1 - w] + v
            )
    selected = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i, c] != dp[i - 1, c]:
            selected.append(i - 1)
            c -= int(weights[i - 1])
    return selected, float(dp[n, capacity])


def _fmt_php(val: float) -> str:
    if val >= 1e6:
        return f"₱{val / 1e6:.2f}M"
    if val >= 1e3:
        return f"₱{val / 1e3:.1f}K"
    return f"₱{val:,.0f}"


def render(df: pd.DataFrame):
    """
    Tab 5: Cost of Poor Quality (PAF) & 0/1 Knapsack Resource Allocation
    All PAF totals and Knapsack allocations are computed dynamically from the scoped dataset.
    """
    with st.container(border=True):
        st.markdown(
            """
            <div class="superset-summary-banner-anchor" style="display:none;"></div>
            <div class="superset-chart-header" style="margin-bottom: 2px;">
                <div>
                    <h3 class="superset-chart-title" style="font-size: 0.88rem;">Cost of Poor Quality & Sprint Fix Prioritizer</h3>
                </div>
                <span class="superset-pill pill-warning" style="font-size: 0.64rem;">Objective 3</span>
            </div>
            """,
            unsafe_allow_html=True
        )
        st.caption("PAF cost escalation from requirements through production escape, with Philippine statutory liability overlays and 0/1 Knapsack sprint optimization.")

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # Statutory checkboxes & Knapsack sprint capacity
    c_stat, c_knap = st.columns([1, 1])

    with c_stat:
        with st.container(border=True, height=635):
            st.markdown(
                """
                <div class="superset-chart-header">
                    <div>
                        <h4 class="superset-chart-title">Philippine Statutory Liability Overlays</h4>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption("Toggle active penalty regimes to model regulatory exposure; rates applied per applicable HRIS module.")

            b1, b2 = st.columns(2)
            with b1:
                bir_active = st.checkbox("BIR 25% Surcharge (Payroll)", value=True, help="Section 248 Tax Code")
                dpa_active = st.checkbox("RA 10173 DPA 15% (Data Modules)", value=True, help="Data Privacy Act — PII-handling modules")
                settlement_active = st.checkbox("BSP Settlement 5% (Payroll, Expenses)", value=True, help="Electronic settlement reversal & BSP circular penalties — Payroll & Expenses modules")
            with b2:
                sss_active = st.checkbox("SSS/PhilHealth 10% (Payroll)", value=True, help="SSS employer delinquency & PhilHealth remittance")
                dole_active = st.checkbox("DOLE 5% (Payroll, Attendance, Leave, RBAC, Employees, Performance)", value=True, help="Labor Code Arts. 83–87 wage, leave & labor-record standards (PD 442)")

            active_penalties = set()
            if bir_active: active_penalties.add("bir")
            if dpa_active: active_penalties.add("dpa")
            if sss_active: active_penalties.add("sss")
            if dole_active: active_penalties.add("dole")
            if settlement_active: active_penalties.add("settlement")

            def get_ticket_statutory(mod):
                rate = 0.0
                for p_key in active_penalties:
                    if mod in STATUTORY_PENALTIES[p_key]["modules"]:
                        rate += STATUTORY_PENALTIES[p_key]["rate"]
                return rate

            # Compute live PAF metrics on bugs only (n=1,131) using 1:4:15 Agile SaaS baseline + escape rates
            paf_df = df[df["type"] == "Bug"].copy() if "type" in df.columns else df.copy()
            paf_df["base_hrs"] = paf_df["severity"].map(BASE_FIX_HRS).fillna(1)
            paf_df["domain_mult"] = paf_df["module"].map(DOMAIN_MULT).fillna(DEFAULT_MULT)
            paf_df["esc_rate"] = paf_df["severity"].map(ESCAPE_RATE).fillna(0.05)
            paf_df["stat_rate"] = np.where(
                paf_df["severity"].isin(STAT_ELIGIBLE_SEVERITIES),
                paf_df["module"].apply(get_ticket_statutory),
                0.0,
            )

            # Prevention = H_i × R_eng × 1
            c_prev = float((paf_df["base_hrs"] * HOURLY_RATE * BOEHM_PREVENTION).sum())
            c_appr = c_prev * 1.5
            c_int = float((paf_df["base_hrs"] * HOURLY_RATE * paf_df["domain_mult"] * BOEHM_STAGING * (1 - paf_df["esc_rate"])).sum())
            c_ext_base = paf_df["base_hrs"] * HOURLY_RATE * paf_df["domain_mult"] * BOEHM_PRODUCTION * paf_df["esc_rate"]
            c_ext = float((c_ext_base * (1 + paf_df["stat_rate"])).sum())
            c_stat_only = float((c_ext_base * paf_df["stat_rate"]).sum())

            ext_mult = (c_ext / c_prev) if c_prev > 0 else 0.0
            int_mult = (c_int / c_prev) if c_prev > 0 else 0.0

            st.markdown(
                f"""
                <div class="superset-scope-banner">
                    <span>Modeled Statutory Overlay Exposure (Selected Regimes): <b>{_fmt_php(c_stat_only)}</b> across {len(paf_df):,} tickets</span>
                    <span class="superset-pill pill-danger">Statutory Rigor</span>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.markdown(
                "- **Payroll (+25%):** BIR Sec. 248 tax surcharge & remittance penalties.\n"
                "- **Data Modules (+15%):** RA 10173 DPA — Settings & RBAC, Employees, Users, Compliance, Auth & Gateway, Profile & Account Settings, Audit Logs.\n"
                "- **Payroll (+10%):** SSS/PhilHealth employer delinquency surcharge.\n"
                "- **Payroll, Attendance, Leave, Settings & RBAC, Employees, Performance (+5%):** DOLE Labor Code Arts. 83–87 wage, leave & labor-record standards (PD 442).\n"
                "- **Payroll, Expenses (+5%):** BSP electronic settlement reversal & monetary penalty exposure."
            )

    with c_knap:
        with st.container(border=True, height=635):
            st.markdown(
                """
                <div class="superset-chart-header">
                    <div>
                        <h4 class="superset-chart-title">Sprint QA Fix Prioritizer</h4>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption("0/1 Knapsack solver — selects the highest avoided-cost tickets within the available QA remediation hours. Optimization uses the active unresolved backlog (n = 60) and manuscript-aligned remediation weights (Critical=8h, Major=4h, Minor=2h, Trivial=1h).")

            sprint_capacity = st.select_slider(
                "Sprint QA Remediation Hours (Capacity W):",
                options=[20, 40, 80, 120, 160],
                value=80,
                help="Total available QA engineering hours allocated for defect fix verification."
            )

            open_mask = (df["is_resolved"] == 0) if "is_resolved" in df.columns else (df["status"] != "Verified")
            bug_mask = (df["type"] == "Bug") if "type" in df.columns else pd.Series(True, index=df.index)
            combined_mask = open_mask & bug_mask
            backlog_df = df[combined_mask].copy() if combined_mask.any() else df[bug_mask].copy()

            backlog_df["weight"] = backlog_df["severity"].map(BASE_FIX_HRS).fillna(1).astype(int)
            backlog_df["domain_mult"] = backlog_df["module"].map(DOMAIN_MULT).fillna(DEFAULT_MULT)
            backlog_df["stat_rate"] = np.where(
                backlog_df["severity"].isin(STAT_ELIGIBLE_SEVERITIES),
                backlog_df["module"].apply(get_ticket_statutory),
                0.0,
            )
            backlog_df["base_hrs"] = backlog_df["severity"].map(BASE_FIX_HRS).fillna(1)
            backlog_df["avoided_val"] = (
                backlog_df["base_hrs"] * HOURLY_RATE * backlog_df["domain_mult"]
                * (BOEHM_PRODUCTION * (1 + backlog_df["stat_rate"]) - BOEHM_STAGING)
            )

            weights = backlog_df["weight"].values.astype(int)
            values = backlog_df["avoided_val"].values

            selected_idx, opt_value = knapsack_01(weights, values, sprint_capacity)
            selected_df = backlog_df.iloc[selected_idx].copy()
            hours_used = int(selected_df["weight"].sum()) if len(selected_df) > 0 else 0
            budget_eff = (hours_used / sprint_capacity * 100) if sprint_capacity > 0 else 0.0

            m1, m2 = st.columns(2)
            with m1:
                st.markdown(
                    f"""
                    <div class="superset-kpi-header">
                        <span class="superset-kpi-label">Avoided Downstream Liability</span>
                        <span class="superset-pill pill-success">Optimized</span>
                    </div>
                    <div class="superset-kpi-value" style="color: #45B880;">{_fmt_php(opt_value)}</div>
                    <div class="superset-kpi-subtext">{len(selected_df)} of {len(backlog_df)} unresolved tickets selected</div>
                    """,
                    unsafe_allow_html=True
                )
            with m2:
                st.markdown(
                    f"""
                    <div class="superset-kpi-header">
                        <span class="superset-kpi-label">QA Capacity Utilization</span>
                        <span class="superset-pill pill-info">{budget_eff:.1f}%</span>
                    </div>
                    <div class="superset-kpi-value">{hours_used} / {sprint_capacity} <span style="font-size:1.0rem;font-weight:400;color:#64748B;">hrs</span></div>
                    <div class="superset-kpi-subtext">Maximizes avoided cost within sprint hours</div>
                    """,
                    unsafe_allow_html=True
                )

            st.markdown(
                f"""
                <div class="superset-scope-banner" style="margin-top: 8px;">
                    <span>Sprint allocation selects <b>{len(selected_df)} of {len(backlog_df)}</b> open tickets · Avoided liability: <b>{_fmt_php(opt_value)}</b></span>
                    <span class="superset-pill pill-success">Knapsack Optimal</span>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.markdown(
                "- **w (weight):** QA inspection hours · **v (value):** Avoided downstream liability\n"
                "- **W (capacity):** Sprint hours budget · **Solver:** Exact 0/1 DP — global optimum guaranteed"
            )

    st.markdown("<div style='height: 2px;'></div>", unsafe_allow_html=True)

    # PAF Cost Escalation Architecture (4 Live Superset Big Number Cards)
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        with st.container(border=True, height=125):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">1. Prevention (Reqs)</span>
                    <span class="superset-pill pill-success" style="font-size: 0.64rem;">1.0x Base</span>
                </div>
                <div class="superset-kpi-value" style="color: #45B880; font-size: 1.40rem; line-height: 1.1;">{_fmt_php(c_prev)}</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Early requirements review</div>
                """,
                unsafe_allow_html=True
            )
    with p2:
        with st.container(border=True, height=125):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">2. Appraisal (QA)</span>
                    <span class="superset-pill pill-info" style="font-size: 0.64rem;">1.5x Multiplier</span>
                </div>
                <div class="superset-kpi-value" style="color: #1FA8C9; font-size: 1.40rem; line-height: 1.1;">{_fmt_php(c_appr)}</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Automated & manual QA testing</div>
                """,
                unsafe_allow_html=True
            )
    with p3:
        with st.container(border=True, height=125):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">3. Internal Failure</span>
                    <span class="superset-pill pill-warning" style="font-size: 0.64rem;">{int_mult:.1f}x Staging</span>
                </div>
                <div class="superset-kpi-value" style="color: #FF7F44; font-size: 1.40rem; line-height: 1.1;">{_fmt_php(c_int)}</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Fixes found during staging testing</div>
                """,
                unsafe_allow_html=True
            )
    with p4:
        with st.container(border=True, height=125):
            st.markdown(
                f"""
                <div class="superset-kpi-header" style="margin-bottom: 2px;">
                    <span class="superset-kpi-label" style="font-size: 0.68rem;">4. External Failure</span>
                    <span class="superset-pill pill-danger" style="font-size: 0.64rem;">{ext_mult:.1f}x Escape</span>
                </div>
                <div class="superset-kpi-value" style="color: #E04355; font-size: 1.40rem; line-height: 1.1;">{_fmt_php(c_ext)}</div>
                <div class="superset-kpi-subtext" style="font-size: 0.68rem;">Live hotfixes + statutory penalties</div>
                """,
                unsafe_allow_html=True
            )

    # Knapsack Remediated Tickets Table
    st.markdown("<div style='height: 4px;'></div>", unsafe_allow_html=True)
    if len(selected_df) > 0:
        with st.container(border=True):
            st.markdown(
                f"""
                <div class="superset-chart-header" style="margin-bottom: 4px;">
                    <div>
                        <h4 class="superset-chart-title">Optimal Remediation Candidates ({len(selected_df)} Selected Tickets)</h4>
                    </div>
                    <span class="superset-pill pill-success">Sprint Allocation</span>
                </div>
                """,
                unsafe_allow_html=True
            )
            st.caption("Ranked by avoided CoPQ exposure per QA remediation hour")
            col_candidates = ["ticket_id", "key", "module", "submodule", "sub_module", "severity", "weight", "avoided_val", "title"]
            display_cols = [c for c in col_candidates if c in selected_df.columns]
            view_df = selected_df[display_cols].sort_values("avoided_val", ascending=False).copy()

            id_col = "ticket_id" if "ticket_id" in view_df.columns else "key"
            sub_col = "submodule" if "submodule" in view_df.columns else "sub_module"

            _knap_slice = view_df.head(15)
            st.dataframe(
                _knap_slice,
                use_container_width=True,
                hide_index=True,
                height=min(38 + len(_knap_slice) * 35, 280),
                column_config={
                    id_col: st.column_config.TextColumn("Ticket ID"),
                    "module": st.column_config.TextColumn("Module"),
                    sub_col: st.column_config.TextColumn("Submodule"),
                    "severity": st.column_config.TextColumn("Severity"),
                    "weight": st.column_config.NumberColumn("QA Hours", format="%d hrs"),
                    "avoided_val": st.column_config.NumberColumn("Avoided Liability", format="₱%d"),
                    "title": st.column_config.TextColumn("Defect Title"),
                }
            )
