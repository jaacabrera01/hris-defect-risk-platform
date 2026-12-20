import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import sys
import numpy as np

sys.path.append(str(Path(__file__).parent.parent))
import ui

DATA_PATH = Path(__file__).parent.parent.parent / "dataset" / "defects_use this 1120206.xlsx"

st.set_page_config(
    page_title="Cost Estimator | Capstone",
    page_icon="💰",
    layout="wide",
)

# ── Constants ─────────────────────────────────────────────────────────────────

# Calibrated Agile SaaS shift-left multipliers (1:4:15) & severity-weighted escape rates
# Grounded in Boehm (1981) shift-left principle, calibrated to modern SaaS (Krasner, 2022; Tunkel & Herbold, 2022)
BOEHM_PREVENTION = 1
BOEHM_STAGING    = 4
BOEHM_PRODUCTION = 15
ESCAPE_RATE = {"Critical": 0.20, "Major": 0.10, "Minor": 0.05, "Trivial": 0.02, "Blocker": 0.20, "High": 0.10, "Medium": 0.05, "Low": 0.02, "Unknown": 0.05}
STAT_ELIGIBLE_SEVERITIES = {"Critical", "Major", "Blocker", "High"}

# HRIS domain risk multipliers (Payroll/Tax: 3.5×, RBAC/Privacy: 3.0×,
# Attendance/Compliance: 2.0–2.5×, Others: 1.0–1.5×)
DOMAIN_MULT = {
    # 8 Canonical Modules
    "Payroll":                          3.5,
    "Role-Based Access Control (RBAC)": 3.0,
    "Attendance":                       2.5,
    "Shifts & Scheduling":              2.0,
    "Core HR / Employees":              1.5,
    "Leave Management":                 1.5,
    "Expense Claims":                   1.5,
    "Performance":                      1.5,
    "System & Dashboard":               1.0,
    # Legacy / granular keys for backward compatibility
    "Timesheet":                        2.5,
    "User Management":                  3.0,
    "Login":                            3.0,
    "Compliance":                       2.5,
    "Audit Logs":                       2.0,
    "Employees":                        1.5,
    "Leave":                            1.5,
    "Expense":                          1.5,
    "Expenses":                         1.5,
    "Dashboard":                        1.0,
    "Departments":                      1.0,
    "FAQs":                             1.0,
    "My Profile":                       1.0,
    "Positions":                        1.0,
    "Settings":                         1.0,
}
DEFAULT_MULT = 1.0

# Philippine statutory risk overlays — individual rates applied on top of
# the base external failure cost for qualifying modules.
STATUTORY_PENALTIES = {
    "bir":  {"name": "BIR 25% Tax Surcharge (Sec. 248 NIRC)", "rate": 0.25, "modules": ["Payroll"]},
    "sss":  {"name": "SSS/PhilHealth/Pag-IBIG Contribution Penalty (10%)", "rate": 0.10, "modules": ["Payroll", "Attendance", "Timesheet"]},
    "dole": {"name": "DOLE Labor Standards & Dispute Liability (5%)", "rate": 0.05, "modules": ["Attendance", "Leave Management", "Leave", "Shifts & Scheduling", "Timesheet"]},
    "bank": {"name": "Bank Direct-Deposit Stop-Payment Clearing Fees (5%)", "rate": 0.05, "modules": ["Payroll"]},
    "dpa":  {"name": "RA 10173 Data Privacy Regulatory Penalty (15%)", "rate": 0.15, "modules": ["Role-Based Access Control (RBAC)", "Core HR / Employees", "Employees", "User Management"]},
}

def get_statutory_rate(module: str, active_penalties=None) -> float:
    if active_penalties is None:
        active_penalties = set(STATUTORY_PENALTIES.keys())
    rate = 0.0
    for p_key, p_info in STATUTORY_PENALTIES.items():
        if p_key in active_penalties and module in p_info["modules"]:
            rate += p_info["rate"]
    return rate


@st.cache_data
def load_data():
    df = pd.read_excel(DATA_PATH)
    df["severity"]        = df["severity"].fillna("Unknown")
    df["module"]          = df["module"].fillna("Unknown")
    df["root_cause"]      = df["root_cause"].fillna("Unknown")
    df["status"]          = df["status"].fillna("Unknown")
    df["resolution_days"] = pd.to_numeric(df["resolution_days"], errors="coerce")
    return df


def knapsack_01(weights: np.ndarray, values: np.ndarray, capacity: int):
    """
    Exact 0/1 Knapsack via dynamic programming.

    Returns (selected_indices, optimal_value) where selected_indices is the
    list of row positions in the input arrays that maximize total value
    subject to sum(weights[i]) <= capacity.
    """
    n = len(weights)
    dp = np.zeros((n + 1, capacity + 1), dtype=np.float64)

    for i in range(1, n + 1):
        w = int(weights[i - 1])
        v = float(values[i - 1])
        dp[i] = dp[i - 1].copy()
        if w <= capacity:
            dp[i, w:] = np.maximum(
                dp[i - 1, w:],
                dp[i - 1, :capacity + 1 - w] + v,
            )

    # Traceback to recover selected items
    selected = []
    c = capacity
    for i in range(n, 0, -1):
        if dp[i, c] != dp[i - 1, c]:
            selected.append(i - 1)
            c -= int(weights[i - 1])

    return selected, float(dp[n, capacity]), dp[n]   # return full row for efficiency curve


# ── Load & filter ─────────────────────────────────────────────────────────────

df = load_data()

ui.render_capstone_header(
    title="Defect Remediation Cost & Financial Impact",
    subtitle="PAF Cost Framework · Shift-Left Economics · QA Budget Optimization (PHP ₱)",
    badge="ANALYTICS MODULE 4",
    icon="💰",
)
ui.render_sidebar(df=df, active_page="cost_estimator")

open_statuses = {"New", "Backlog", "Triaged", "In progress", "In Progress"}

col_scope, _ = st.columns([3, 1])
with col_scope:
    scope_choice = st.radio(
        "Analysis Scope",
        [f"Entire Defect Catalog ({len(df):,} Tickets)", "Unresolved Backlog Burden Only (Open Backlog)"],
        horizontal=True,
    )

working_df = (
    df[df["status"].isin(open_statuses)].copy()
    if "Backlog" in scope_choice
    else df.copy()
)

# ── Pre-compute base severity hours (used by multiple tabs) ───────────────────
# Harmonized to ISTQB 4-tier standard with backward-compatible fallbacks
_DEFAULT_FIX_HRS = {
    "Critical": 16, "Major": 8, "Minor": 4, "Trivial": 1,
    "Blocker": 16, "High": 8, "Medium": 4, "Low": 1, "Unknown": 1
}
_base = working_df.copy()
_base["hours"]    = _base["severity"].map(_DEFAULT_FIX_HRS).fillna(1)
_base["cost_php"] = _base["hours"] * 500
total_hours_ref   = _base["hours"].sum()
total_cost_ref    = _base["cost_php"].sum()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_paf, tab_knapsack, tab_severity, tab_empirical, tab_roi = st.tabs([
    "🏗️ PAF Cost Framework",
    "🎒 Knapsack Budget Optimizer",
    "⚙️ Severity-Weighted Labor Model",
    "⏱️ Empirical Resolution Days Model",
    "📈 Shift-Left ROI Model",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — PAF COST FRAMEWORK
# Prevention · Appraisal · Failure (Internal + External)
# Calibrated Agile SaaS 1:4:15 shift-left multiplier + Philippine statutory overlays
# ══════════════════════════════════════════════════════════════════════════════
with tab_paf:
    st.markdown("#### PAF Model Configuration")
    st.caption(
        "Base engineering fix hours per severity tier, blended developer rate, and statutory overlay toggle. "
        "Scales each cost component using the calibrated 1:4:15 Agile SaaS shift-left multiplier, severity-weighted escape rates, and HRIS domain risk weights."
    )

    cfg1, cfg2, cfg3, cfg4, cfg5, cfg6 = st.columns(6)
    fix_hrs = {
        "Critical": cfg1.number_input("Critical (hrs)", value=16, min_value=1, key="pf_crit"),
        "Major":    cfg2.number_input("Major (hrs)",    value=8,  min_value=1, key="pf_maj"),
        "Minor":    cfg3.number_input("Minor (hrs)",    value=4,  min_value=1, key="pf_min"),
        "Trivial":  cfg4.number_input("Trivial (hrs)",  value=1,  min_value=1, key="pf_triv"),
        "Blocker":  16, "High": 8, "Medium": 4, "Low": 1, "Unknown": 1,
    }
    hourly_rate_paf = cfg5.number_input("Rate (₱/hr)", value=500, min_value=50, step=50, key="pf_rate")
    statutory_on    = cfg6.toggle("Statutory Overlays", value=True)

    with st.expander("⚖️ Fine-Grained Philippine Statutory Penalty Controls (NIRC / DOLE / RA 10173)", expanded=False):
        c_p1, c_p2, c_p3, c_p4, c_p5 = st.columns(5)
        t_bir  = c_p1.checkbox("BIR 25% Tax Surcharge", value=True, help="Section 248 NIRC tax cutoff penalty on Payroll")
        t_sss  = c_p2.checkbox("SSS/PhilHealth 10%", value=True, help="Statutory contribution delay penalties on Payroll & Attendance")
        t_dole = c_p3.checkbox("DOLE 5% Labor Dispute", value=True, help="Mandatory labor standards compliance on Attendance & Leave")
        t_bank = c_p4.checkbox("Bank 5% Stop-Payment", value=True, help="ACH/PESONet batch disbursement rejection clearing fees")
        t_dpa  = c_p5.checkbox("RA 10173 15% DPA Penalty", value=True, help="Data Privacy Act regulatory breach on RBAC & Employee Data")

    active_stat_keys = set()
    if statutory_on:
        if t_bir:  active_stat_keys.add("bir")
        if t_sss:  active_stat_keys.add("sss")
        if t_dole: active_stat_keys.add("dole")
        if t_bank: active_stat_keys.add("bank")
        if t_dpa:  active_stat_keys.add("dpa")

    # Compute PAF components per ticket
    paf = working_df.copy()
    paf["base_hrs"]       = paf["severity"].map(fix_hrs).fillna(1)
    paf["domain_mult"]    = paf["module"].map(DOMAIN_MULT).fillna(DEFAULT_MULT)
    paf["esc_rate"]       = paf["severity"].map(ESCAPE_RATE).fillna(0.05)
    paf["statutory_rate"] = np.where(
        paf["severity"].isin(STAT_ELIGIBLE_SEVERITIES),
        paf["module"].apply(lambda m: get_statutory_rate(m, active_stat_keys)),
        0.0,
    )

    paf["c_prevention"] = (
        paf["base_hrs"] * hourly_rate_paf * BOEHM_PREVENTION
    )
    paf["c_appraisal"] = (
        paf["c_prevention"] * 1.5
    )
    paf["c_internal"] = (
        paf["base_hrs"] * hourly_rate_paf * paf["domain_mult"] * BOEHM_STAGING * (1 - paf["esc_rate"])
    )
    # External failure = production hotfix (15× × escape rate) + statutory penalties on Critical/Major
    paf["c_ext_base"]  = paf["base_hrs"] * hourly_rate_paf * paf["domain_mult"] * BOEHM_PRODUCTION * paf["esc_rate"]
    paf["c_statutory"] = paf["c_ext_base"] * paf["statutory_rate"]
    paf["c_external"]  = paf["c_ext_base"] + paf["c_statutory"]

    total_prev  = paf["c_prevention"].sum()
    total_appr  = paf["c_appraisal"].sum()
    total_int   = paf["c_internal"].sum()
    total_ext   = paf["c_external"].sum()
    total_stat  = paf["c_statutory"].sum()

    # ── KPI Cards ──────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            ui.render_kpi_card(
                "C_Prevention", f"₱{total_prev:,.0f}",
                f"1× baseline · {len(paf):,} tickets", "🛡️", "#10B981",
            ), unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            ui.render_kpi_card(
                "C_Internal Failure", f"₱{total_int:,.0f}",
                "4× staging fix cost (caught in QA)", "🔧", "#F59E0B",
            ), unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            ui.render_kpi_card(
                "C_External Failure", f"₱{total_ext:,.0f}",
                "15× production escape + Crit/Maj penalties", "🚨", "#EF4444",
            ), unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            ui.render_kpi_card(
                "Statutory Exposure", f"₱{total_stat:,.0f}",
                "BIR · DOLE · SSS/PhilHealth/Pag-IBIG" if statutory_on else "Overlays disabled",
                "⚖️", "#7C3AED",
            ), unsafe_allow_html=True,
        )

    st.write("")

    # ── Grouped bar: 3 scenarios by module ────────────────────────────────────
    by_mod = (
        paf.groupby("module")
        .agg(
            prevention=("c_prevention", "sum"),
            internal  =("c_internal",   "sum"),
            external  =("c_external",   "sum"),
            statutory =("c_statutory",  "sum"),
            tickets   =("ticket_id",    "count"),
        )
        .sort_values("external", ascending=False)
        .reset_index()
    )

    fig_paf = go.Figure()
    fig_paf.add_trace(go.Bar(
        name="Prevention (1×)", x=by_mod["module"], y=by_mod["prevention"],
        marker_color="#10B981",
        hovertemplate="<b>%{x}</b><br>Prevention: ₱%{y:,.0f}<extra></extra>",
    ))
    fig_paf.add_trace(go.Bar(
        name="Staging Fix (4×)", x=by_mod["module"], y=by_mod["internal"],
        marker_color="#F59E0B",
        hovertemplate="<b>%{x}</b><br>Staging Fix: ₱%{y:,.0f}<extra></extra>",
    ))
    fig_paf.add_trace(go.Bar(
        name="Production Escape (15×)", x=by_mod["module"], y=by_mod["external"],
        marker_color="#EF4444",
        hovertemplate="<b>%{x}</b><br>Production Escape: ₱%{y:,.0f}<extra></extra>",
    ))
    fig_paf.update_layout(
        barmode="group",
        title="PAF Cost Comparison by HRIS Module — Prevention vs. Staging vs. Production (₱)",
    )
    ui.format_plot(fig_paf, height=440)
    st.plotly_chart(fig_paf, use_container_width=True)

    # ── Shift-left multiplier callout ─────────────────────────────────────────
    ratio_int_prev = total_int / max(total_prev, 1)
    ratio_ext_prev = total_ext / max(total_prev, 1)
    st.info(
        f"**Calibrated Shift-Left Proof:** Staging fixes cost **{ratio_int_prev:.1f}×** prevention "
        f"and escaped production hotfixes cost **{ratio_ext_prev:.1f}×** prevention under the calibrated 1:4:15 Agile SaaS model (grounded in Boehm, 1981; Krasner, 2022)."
    )

    # ── Statutory overlay breakdown table ────────────────────────────────────
    if statutory_on:
        st.markdown("#### Philippine Statutory Risk Overlay Detail")
        st.caption(
            "Estimated regulatory penalty exposure on top of the 15× production hotfix cost "
            "for Critical/Major defects that escape to production in high-compliance HRIS modules."
        )
        stat_rows = []
        for module, penalties in STATUTORY_MODULES.items():
            mod_df = paf[paf["module"] == module]
            if len(mod_df) == 0:
                continue
            base_ext_sum = mod_df["c_ext_base"].sum()
            total_stat_mod = mod_df["c_statutory"].sum()
            for penalty_name, rate in penalties.items():
                stat_rows.append({
                    "Module": module,
                    "Statutory Risk Item": penalty_name,
                    "Rate": f"{rate * 100:.0f}%",
                    "Tickets Exposed": len(mod_df),
                    "Estimated Exposure (₱)": base_ext_sum * rate,
                })
        if stat_rows:
            stat_df = pd.DataFrame(stat_rows).sort_values("Estimated Exposure (₱)", ascending=False)
            st.dataframe(
                stat_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Module":               st.column_config.TextColumn("Module"),
                    "Statutory Risk Item":  st.column_config.TextColumn("Statutory Risk Item"),
                    "Rate":                 st.column_config.TextColumn("Rate"),
                    "Tickets Exposed":      st.column_config.NumberColumn("Tickets"),
                    "Estimated Exposure (₱)": st.column_config.NumberColumn(
                        "Exposure (₱)", format="₱%.0f"
                    ),
                },
            )

    # ── PAF summary table ─────────────────────────────────────────────────────
    st.markdown("#### PAF Module Summary")
    display_mod = by_mod.copy()
    display_mod["shift_left_savings"] = display_mod["external"] - display_mod["prevention"]
    st.dataframe(
        display_mod[[
            "module", "tickets", "prevention", "internal", "external",
            "statutory", "shift_left_savings",
        ]],
        use_container_width=True,
        hide_index=True,
        column_config={
            "module":             st.column_config.TextColumn("Module"),
            "tickets":            st.column_config.NumberColumn("Tickets"),
            "prevention":         st.column_config.NumberColumn("C_Prevention (₱)",       format="₱%.0f"),
            "internal":           st.column_config.NumberColumn("C_Internal Failure (₱)", format="₱%.0f"),
            "external":           st.column_config.NumberColumn("C_External Failure (₱)", format="₱%.0f"),
            "statutory":          st.column_config.NumberColumn("Statutory Overlay (₱)",  format="₱%.0f"),
            "shift_left_savings": st.column_config.NumberColumn("Shift-Left Savings (₱)", format="₱%.0f"),
        },
    )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — KNAPSACK QA BUDGET OPTIMIZER
# 0/1 Knapsack DP: maximize avoided CoPQ liability within a sprint QA budget
# ══════════════════════════════════════════════════════════════════════════════
with tab_knapsack:
    st.markdown("#### QA Inspection Budget Optimizer")
    st.caption(
        "Given a finite QA sprint capacity, this optimizer selects the set of defect tickets "
        "that maximizes avoided production liability (C_External − C_Internal). "
        "Uses exact 0/1 Knapsack dynamic programming."
    )

    kcfg1, kcfg2, kcfg3, kcfg4, kcfg5 = st.columns(5)
    inspect_hrs = {
        "Critical": kcfg1.number_input("Critical (inspect hrs)", value=4, min_value=1, key="k_crit"),
        "Major":    kcfg2.number_input("Major (inspect hrs)",    value=2, min_value=1, key="k_maj"),
        "Minor":    kcfg3.number_input("Minor (inspect hrs)",    value=1, min_value=1, key="k_min"),
        "Trivial":  kcfg4.number_input("Trivial (inspect hrs)",  value=1, min_value=1, key="k_triv"),
        "Blocker":  4, "High": 2, "Medium": 1, "Low": 1, "Unknown": 1,
    }
    hourly_rate_k = kcfg5.number_input("Rate (₱/hr)", value=500, min_value=50, step=50, key="k_rate")

    st.markdown("**Sprint QA Inspection Hours Allocation:**")
    kp1, kp2, kp3, kp4, kp5 = st.columns(5)
    if kp1.button("⚡ 20h Sprint (Hotfix)"):
        st.session_state["knapsack_capacity"] = 20
    if kp2.button("⚡ 40h Sprint (1 Tester-Wk)"):
        st.session_state["knapsack_capacity"] = 40
    if kp3.button("⭐ 80h Sprint (Standard 2-Wk)"):
        st.session_state["knapsack_capacity"] = 80
    if kp4.button("⚡ 120h Sprint (3 Tester-Wks)"):
        st.session_state["knapsack_capacity"] = 120
    if kp5.button("🚀 160h Sprint (Full Team)"):
        st.session_state["knapsack_capacity"] = 160

    curr_cap = st.session_state.get("knapsack_capacity", 80)
    budget_hours = st.slider(
        "Available QA Sprint Capacity (hours)",
        min_value=10, max_value=300, value=curr_cap, step=10,
        help="Total inspection hours available in the QA sprint. The optimizer selects tickets that fit within this budget.",
    )

    # Compute per-ticket avoided cost (value in knapsack terms)
    k_df = working_df.copy()
    k_df["weight"]          = k_df["severity"].map(inspect_hrs).fillna(1).astype(int)
    k_df["domain_mult"]     = k_df["module"].map(DOMAIN_MULT).fillna(DEFAULT_MULT)
    k_df["statutory_rate"]  = np.where(
        k_df["severity"].isin(STAT_ELIGIBLE_SEVERITIES),
        k_df["module"].apply(get_statutory_rate),
        0.0,
    )
    k_df["base_hrs"]        = k_df["severity"].map({
        "Critical": 16, "Major": 8, "Minor": 4, "Trivial": 1,
        "Blocker": 16, "High": 8, "Medium": 4, "Low": 1, "Unknown": 1,
    }).fillna(1)

    # Avoided cost = external failure − internal failure
    k_df["c_ext_base"]    = k_df["base_hrs"] * hourly_rate_k * k_df["domain_mult"] * BOEHM_PRODUCTION
    k_df["c_avoided"]     = (
        k_df["base_hrs"] * hourly_rate_k * k_df["domain_mult"]
        * (BOEHM_PRODUCTION * (1 + k_df["statutory_rate"]) - BOEHM_STAGING)
    )

    weights_arr = k_df["weight"].values.astype(int)
    values_arr  = k_df["c_avoided"].values

    selected_idx, optimal_value, dp_row = knapsack_01(weights_arr, values_arr, budget_hours)
    selected_df = k_df.iloc[selected_idx].copy()

    total_avoided_all = k_df["c_avoided"].sum()
    pct_covered       = optimal_value / max(total_avoided_all, 1) * 100
    total_weight_used = selected_df["weight"].sum()

    # ── KPI Cards ──────────────────────────────────────────────────────────────
    kk1, kk2, kk3, kk4 = st.columns(4)
    with kk1:
        st.markdown(
            ui.render_kpi_card(
                "Tickets Selected", f"{len(selected_df):,}",
                f"of {len(k_df):,} eligible tickets", "🎯", "#2563EB",
            ), unsafe_allow_html=True,
        )
    with kk2:
        st.markdown(
            ui.render_kpi_card(
                "Inspection Hours Used", f"{total_weight_used:,} hrs",
                f"of {budget_hours:,} hr budget", "⏱️", "#F59E0B",
            ), unsafe_allow_html=True,
        )
    with kk3:
        st.markdown(
            ui.render_kpi_card(
                "CoPQ Value Captured", f"₱{optimal_value:,.0f}",
                "Avoided production liability", "💡", "#10B981",
            ), unsafe_allow_html=True,
        )
    with kk4:
        st.markdown(
            ui.render_kpi_card(
                "% Exposure Covered", f"{pct_covered:.1f}%",
                f"of ₱{total_avoided_all:,.0f} total exposure", "📊", "#7C3AED",
            ), unsafe_allow_html=True,
        )

    st.write("")

    col_sel, col_curve = st.columns([3, 2])

    with col_sel:
        st.markdown(f"**Selected Tickets — Optimal Inspection Set ({len(selected_df)} tickets)**")
        if len(selected_df) > 0:
            display_sel = selected_df[[
                "ticket_id", "module", "severity", "title", "weight", "c_avoided",
            ]].sort_values("c_avoided", ascending=False).reset_index(drop=True)
            st.dataframe(
                display_sel,
                use_container_width=True,
                hide_index=True,
                height=380,
                column_config={
                    "ticket_id":  st.column_config.TextColumn("Ticket ID"),
                    "module":     st.column_config.TextColumn("Module"),
                    "severity":   st.column_config.TextColumn("Severity"),
                    "title":      st.column_config.TextColumn("Title"),
                    "weight":     st.column_config.NumberColumn("Inspect Hrs", format="%d hrs"),
                    "c_avoided":  st.column_config.NumberColumn("Avoided Cost (₱)", format="₱%.0f"),
                },
            )
        else:
            st.warning("No tickets fit within the current budget. Increase the sprint capacity.")

    with col_curve:
        st.markdown("**Inspection Efficiency Curve — CoPQ Value vs. Budget**")
        # dp_row[c] = max value achievable with exactly c hours; sample every 10 hrs
        sample_budgets = list(range(0, budget_hours + 1, max(1, budget_hours // 50)))
        if budget_hours not in sample_budgets:
            sample_budgets.append(budget_hours)
        curve_df = pd.DataFrame({
            "Budget (hrs)": sample_budgets,
            "Value Captured (₱)": [dp_row[min(c, budget_hours)] for c in sample_budgets],
        })
        curve_df["% Coverage"] = curve_df["Value Captured (₱)"] / max(total_avoided_all, 1) * 100

        fig_curve = go.Figure()
        fig_curve.add_trace(go.Scatter(
            x=curve_df["Budget (hrs)"],
            y=curve_df["% Coverage"],
            mode="lines+markers",
            line=dict(color="#2563EB", width=2),
            marker=dict(size=4),
            name="CoPQ Coverage (%)",
            hovertemplate="Budget: %{x} hrs<br>Coverage: %{y:.1f}%<extra></extra>",
        ))
        # Highlight current selection
        fig_curve.add_vline(
            x=budget_hours, line_dash="dash", line_color="#EF4444",
            annotation_text=f"{pct_covered:.1f}% at {budget_hours} hrs",
            annotation_position="top left",
        )
        fig_curve.update_layout(
            title="Budget vs. CoPQ Exposure Captured (%)",
            xaxis_title="QA Sprint Budget (hrs)",
            yaxis_title="CoPQ Coverage (%)",
            yaxis=dict(range=[0, 105]),
        )
        ui.format_plot(fig_curve, height=380)
        st.plotly_chart(fig_curve, use_container_width=True)

    # Severity breakdown of selected set
    if len(selected_df) > 0:
        st.markdown("**Selected Ticket Composition by Severity**")
        sev_breakdown = (
            selected_df.groupby("severity")
            .agg(count=("ticket_id", "count"), avoided=("c_avoided", "sum"))
            .reset_index()
            .sort_values("avoided", ascending=False)
        )
        fig_sev = px.bar(
            sev_breakdown, x="severity", y="avoided",
            color="avoided", color_continuous_scale="Blues",
            text=sev_breakdown["avoided"].apply(lambda v: f"₱{v:,.0f}"),
            title="Avoided CoPQ Value by Severity in Selected Set (₱)",
            labels={"avoided": "Avoided Cost (₱)", "severity": "Severity"},
        )
        fig_sev.update_traces(textposition="outside")
        ui.format_plot(fig_sev, height=320)
        st.plotly_chart(fig_sev, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — SEVERITY-WEIGHTED LABOR MODEL (original)
# ══════════════════════════════════════════════════════════════════════════════
with tab_severity:
    st.markdown("#### 1. Configure Engineering Effort Assumptions")
    st.caption("Customize developer triage, coding, and code-review hours by defect severity tier:")

    cfg_c1, cfg_c2, cfg_c3, cfg_c4, cfg_rate = st.columns(5)
    costs = {
        "Critical": cfg_c1.number_input("Critical (hrs)", value=16, min_value=1, key="sev_crit"),
        "Major":    cfg_c2.number_input("Major (hrs)",    value=8,  min_value=1, key="sev_maj"),
        "Minor":    cfg_c3.number_input("Minor (hrs)",    value=4,  min_value=1, key="sev_min"),
        "Trivial":  cfg_c4.number_input("Trivial (hrs)",  value=1,  min_value=1, key="sev_triv"),
        "Blocker":  16, "High": 8, "Medium": 4, "Low": 1, "Unknown": 1,
    }
    hourly_rate = cfg_rate.number_input("Hourly Rate (₱)", value=500, min_value=50, step=50, key="rate1")

    calc = working_df.copy()
    calc["hours"]    = calc["severity"].map(costs).fillna(1)
    calc["cost_php"] = calc["hours"] * hourly_rate

    total_hours = calc["hours"].sum()
    total_cost  = calc["cost_php"].sum()
    avg_cost    = total_cost / max(len(calc), 1)

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            ui.render_kpi_card("Total Developer Hours", f"{total_hours:,.0f} hrs", f"{len(calc):,} tickets evaluated", "⏱️", "#2563EB"),
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            ui.render_kpi_card("Total Estimated Cost", f"₱{total_cost:,.0f}", f"@ ₱{hourly_rate:,}/hr blended rate", "💵", "#DC2626"),
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            ui.render_kpi_card("Average Cost / Ticket", f"₱{avg_cost:,.0f}", "Blended defect unit cost", "🏷️", "#4F46E5"),
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            ui.render_kpi_card("High-Severity Share", f"₱{calc[calc['severity'].isin(['Blocker','Critical'])]['cost_php'].sum():,.0f}", "Blockers & Criticals only", "🔥", "#EA580C"),
            unsafe_allow_html=True,
        )

    st.write("")

    col_mod, col_rc = st.columns(2)

    with col_mod:
        by_module = calc.groupby("module").agg(
            tickets=("ticket_id", "count"),
            total_hours=("hours", "sum"),
            total_cost=("cost_php", "sum"),
        ).sort_values("total_cost", ascending=False).reset_index()

        fig_mod_cost = px.bar(
            by_module, x="module", y="total_cost",
            title="Remediation Cost by HRIS Subsystem (₱)",
            color="total_cost", color_continuous_scale="Blues",
            labels={"total_cost": "Total Cost (₱)", "module": "Module"},
            text=by_module["total_cost"].apply(lambda v: f"₱{v:,.0f}"),
        )
        fig_mod_cost.update_traces(textposition="outside")
        ui.format_plot(fig_mod_cost, height=380)
        st.plotly_chart(fig_mod_cost, use_container_width=True)

    with col_rc:
        by_rc = calc[calc["root_cause"] != "Unknown"].groupby("root_cause").agg(
            tickets=("ticket_id", "count"),
            total_hours=("hours", "sum"),
            total_cost=("cost_php", "sum"),
        ).sort_values("total_cost", ascending=False).reset_index()

        fig_rc_cost = px.bar(
            by_rc, x="total_cost", y="root_cause", orientation="h",
            title="Remediation Cost by Root Cause Driver (₱)",
            color="total_cost", color_continuous_scale="Reds",
            labels={"total_cost": "Total Cost (₱)", "root_cause": "Root Cause"},
            text=by_rc["total_cost"].apply(lambda v: f"₱{v:,.0f}"),
        )
        fig_rc_cost.update_traces(textposition="outside")
        fig_rc_cost.update_layout(yaxis={"categoryorder": "total ascending"})
        ui.format_plot(fig_rc_cost, height=380)
        st.plotly_chart(fig_rc_cost, use_container_width=True)

    st.subheader("Subsystem Financial Summary Table")
    st.dataframe(
        by_module,
        use_container_width=True,
        hide_index=True,
        column_config={
            "module":       st.column_config.TextColumn("Module"),
            "tickets":      st.column_config.NumberColumn("Tickets"),
            "total_hours":  st.column_config.NumberColumn("Total Hours",  format="%.0f hrs"),
            "total_cost":   st.column_config.NumberColumn("Total Cost",   format="₱%.0f"),
        },
    )


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — EMPIRICAL RESOLUTION-DAYS MODEL (original)
# ══════════════════════════════════════════════════════════════════════════════
with tab_empirical:
    st.markdown("#### 2. Historical Duration-Based Labor Cost")
    st.caption("Calculates actual time-to-resolve from logging date to resolution date across tickets with recorded lifecycle data.")

    e_c1, e_c2 = st.columns(2)
    with e_c1:
        hourly_rate2 = st.number_input("Blended Hourly Rate (₱)", value=500, min_value=50, step=50, key="rate2")
    with e_c2:
        hours_per_day = st.slider("Effective Dev Hours Dedicated per Day", min_value=1, max_value=8, value=4, key="hpd")

    calc2 = working_df.dropna(subset=["resolution_days"]).copy()
    calc2["hours"]    = calc2["resolution_days"] * hours_per_day
    calc2["cost_php"] = calc2["hours"] * hourly_rate2

    tot_h2 = calc2["hours"].sum()
    tot_c2 = calc2["cost_php"].sum()

    em1, em2, em3 = st.columns(3)
    with em1:
        st.markdown(ui.render_kpi_card("Recorded Lifecycle Hours", f"{tot_h2:,.0f} hrs", f"{len(calc2)} of {len(working_df)} tickets with dates", "⏳", "#2563EB"), unsafe_allow_html=True)
    with em2:
        st.markdown(ui.render_kpi_card("Total Empirical Exposure", f"₱{tot_c2:,.0f}", "Based on historical duration", "💰", "#10B981"), unsafe_allow_html=True)
    with em3:
        st.markdown(ui.render_kpi_card("Mean Days to Resolution", f"{calc2['resolution_days'].mean():.1f} days", f"Median: {calc2['resolution_days'].median():.1f} days", "📅", "#4F46E5"), unsafe_allow_html=True)

    st.write("")

    by_mod2 = calc2.groupby("module").agg(
        tickets=("ticket_id", "count"),
        avg_days=("resolution_days", "mean"),
        total_hours=("hours", "sum"),
        total_cost=("cost_php", "sum"),
    ).sort_values("total_cost", ascending=False).reset_index()

    fig_emp = px.bar(
        by_mod2, x="module", y="total_cost",
        title="Empirical Remediation Cost by Module (₱)",
        color="total_cost", color_continuous_scale="Greens",
        text=by_mod2["total_cost"].apply(lambda v: f"₱{v:,.0f}"),
    )
    fig_emp.update_traces(textposition="outside")
    ui.format_plot(fig_emp, height=380)
    st.plotly_chart(fig_emp, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — SHIFT-LEFT ROI MODEL (original, updated to reference PAF)
# ══════════════════════════════════════════════════════════════════════════════
with tab_roi:
    st.markdown("#### 3. Shift-Left Quality Engineering Business Case")
    st.markdown(
        """
        Industry benchmarks (Boehm 1981; NIST 2002) show that catching defects during automated
        testing / CI/CD (shift-left) costs **10–100× less** than fixing them post-release.
        Use the PAF Cost Framework tab for the full parametric model; this tab provides a
        quick scenario slider for executive communication.
        """
    )

    savings_slider = st.slider("Target Defect Prevention / Early Catch Rate (%)", 10, 50, 30, 5)
    prevented_cost  = total_cost_ref * (savings_slider / 100.0)
    prevented_hours = total_hours_ref * (savings_slider / 100.0)

    roi1, roi2, roi3 = st.columns(3)
    with roi1:
        st.markdown(ui.render_kpi_card("Potential Financial Savings", f"₱{prevented_cost:,.0f}", f"At {savings_slider}% early prevention", "💡", "#16A34A"), unsafe_allow_html=True)
    with roi2:
        st.markdown(ui.render_kpi_card("Developer Hours Reclaimed", f"{prevented_hours:,.0f} hrs", "Redirected to feature velocity", "🚀", "#2563EB"), unsafe_allow_html=True)
    with roi3:
        st.markdown(ui.render_kpi_card("Target High-Risk Avoidance", f"{int(len(df[df['severity'].isin(['Blocker','Critical'])]) * (savings_slider/100))} tickets", "P1/P2 issues mitigated", "🛡️", "#EA580C"), unsafe_allow_html=True)
