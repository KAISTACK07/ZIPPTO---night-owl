from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.scenario_view import render_simulator
from src.dashboard_data import (
    csv_download_bytes,
    dashboard_kpis,
    filter_city,
    filter_week_range,
    load_aggregate_csv,
    load_aggregate_json,
    scenario_slice,
)


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "outputs"
COLORS = {"navy": "#10243A", "teal": "#087E8B", "mint": "#C9F2E3", "orange": "#F29E4C", "red": "#D85D5D", "blue": "#5B8DEF", "muted": "#64748B"}

st.set_page_config(page_title="Zippto | Night Owl", page_icon="\U0001F319", layout="wide")
st.markdown("""
<style>
    .stApp { background: #F5F7FA; color: #10243A; }
    [data-testid="stHeader"] { background: rgba(245,247,250,.92); }
    .hero { padding: 1.35rem 1.6rem; border-radius: 18px; color: white;
      background: linear-gradient(115deg,#10243A 0%,#164B62 58%,#087E8B 100%); margin-bottom: 1rem; }
    .hero h1 { margin: 0; font-size: 2rem; }
    .hero p { margin: .35rem 0 0; color: #D9E9F0; }
    .note { padding: .75rem 1rem; border-left: 4px solid #087E8B; border-radius: 8px;
      background: white; color: #334155; margin: .35rem 0 1rem; }
    div[data-testid="stMetric"] { background:white; border:1px solid #E3EAF0; padding: .9rem 1rem; border-radius: 12px; }
    h2, h3 { color: #10243A; }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def csv(name: str) -> pd.DataFrame:
    return load_aggregate_csv(OUT, name)


@st.cache_data(show_spinner=False)
def json_file(name: str) -> dict:
    return load_aggregate_json(OUT, name)


def money(value: float, decimals: int = 0) -> str:
    return f"INR {value:,.{decimals}f}"


def format_money_columns(frame: pd.DataFrame, columns: list[str], decimals: int = 0) -> pd.DataFrame:
    formatted = frame.copy()
    for column in columns:
        if column in formatted:
            formatted[column] = formatted[column].map(lambda value: "" if pd.isna(value) else money(float(value), decimals))
    return formatted


def chart(fig, height: int = 360) -> None:
    fig.update_layout(height=height, margin=dict(l=10, r=15, t=42, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="white", font_color=COLORS["navy"], legend_title_text="")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def load_all() -> dict:
    needed = {
        "finance": "financial_summary.csv", "weekly": "weekly_profitability.csv",
        "hourly": "hourly_performance.csv", "city": "city_profitability.csv",
        "city_be": "city_break_even.csv", "store": "store_profitability.csv",
        "store_be": "store_night_break_even.csv", "util": "store_utilisation.csv",
        "retention": "weekly_retention_cohort_matrix.csv", "sensitivity": "financial_sensitivity.csv",
        "balance": "experiment_balance.csv", "novelty": "novelty_sensitivity.csv",
        "city_exp": "experiment_city_heterogeneity.csv", "cuped": "experiment_cuped_sensitivity.csv",
        "reconciliation": "sql_pandas_reconciliation.csv", "cleaning": "cleaning_reconciliation.csv",
    }
    result = {key: csv(file) for key, file in needed.items()}
    empty_files = [name for name, frame in result.items() if frame.empty]
    if empty_files:
        raise ValueError(f"Required aggregate outputs contain no rows: {', '.join(empty_files)}")
    for key in ("city", "city_be", "city_exp", "store", "util"):
        if "city" in result[key]:
            result[key]["city"] = result[key]["city"].astype(str).str.strip()
    result["experiment"] = json_file("experiment_summary.json")
    result["fixed"] = json_file("fixed_cost_reconciliation.json")
    result["integrity"] = json_file("assignment_integrity.json")
    result["answers"] = csv("answers.csv")
    return result


DOWNLOADS = {
    "Business answers (aggregate)": ("answers.csv", "csv"),
    "City profitability": ("city_profitability.csv", "csv"),
    "City break-even": ("city_break_even.csv", "csv"),
    "Store profitability": ("store_profitability.csv", "csv"),
    "Store-night break-even": ("store_night_break_even.csv", "csv"),
    "Weekly profitability": ("weekly_profitability.csv", "csv"),
    "Hourly performance": ("hourly_performance.csv", "csv"),
    "Weekly retention matrix": ("weekly_retention_cohort_matrix.csv", "csv"),
    "Experiment city sensitivity": ("experiment_city_heterogeneity.csv", "csv"),
    "Experiment balance summary": ("experiment_balance.csv", "csv"),
    "Financial sensitivity scenarios": ("financial_sensitivity.csv", "csv"),
    "Experiment summary (aggregate)": ("experiment_summary.json", "json"),
    "Fixed-cost reconciliation": ("fixed_cost_reconciliation.json", "json"),
}


try:
    D = load_all()
except (FileNotFoundError, pd.errors.EmptyDataError, json.JSONDecodeError, ValueError) as exc:
    st.error(f"Dashboard data is unavailable or incomplete: {exc}")
    st.info("Run `python run_pipeline.py` from the repository root, then refresh this page.")
    st.stop()

st.markdown("<div class='hero'><h1>Night Owl | Decision dashboard</h1><p>Zippto quick-commerce | 00:00-04:00 IST | observed operating economics and randomized offer test</p></div>", unsafe_allow_html=True)

finance = D["finance"].set_index("daypart")
night = finance.loc["night"]
exp = D["experiment"]
effect_ci = exp["ci95_customer_bootstrap"]
var = exp["bootstrap_effects"]["variable_contribution"]
kpis = dashboard_kpis(D["finance"], D["answers"], exp, D["fixed"])
st.markdown("<div class='note'><b>Decision read:</b> Night demand is meaningful, but observed night contribution is below zero. Free delivery lifted night orders in the randomized population while reducing variable contribution per assigned customer. Continue targeted optimization; avoid a broad offer rollout on these results.</div>", unsafe_allow_html=True)

k = st.columns(5)
k[0].metric("Delivered orders", f"{kpis['delivered_orders']:,}")
k[1].metric("Night order share (since launch)", f"{kpis['night_order_share_pct_since_launch']:.2f}%")
k[2].metric("Night contribution", money(kpis["night_contribution"]))
k[3].metric("Night contribution / order", money(kpis["night_contribution_per_order"], 2))
k[4].metric("Fixed cost reconciled", "Yes" if kpis["fixed_cost_reconciled"] else "Check")

with st.sidebar:
    st.markdown("### Aggregate downloads")
    download_name = st.selectbox("Choose an output", list(DOWNLOADS))
    filename, kind = DOWNLOADS[download_name]
    download_data = load_aggregate_json(OUT, filename) if kind == "json" else csv_download_bytes(load_aggregate_csv(OUT, filename))
    if kind == "json":
        download_data = json.dumps(download_data, indent=2).encode("utf-8")
    st.download_button("Download selected output", data=download_data, file_name=filename, mime="application/json" if kind == "json" else "text/csv", width="stretch")
    st.caption("Downloads contain full aggregate summaries and are not changed by page filters. Customer-level exports and the local SQLite database are not available here.")

overview, experiment_tab, city_tab, ops_tab, scenarios_tab, quality_tab = st.tabs(["Overview", "Free delivery experiment", "City & store economics", "Operations & retention", "Scenario explorer", "Data quality"])

with overview:
    st.subheader("Observed unit economics")
    st.caption("Contribution includes variable costs and allocated night store cost. It is an observed accounting measure, not a causal estimate.")
    left, right = st.columns([1.05, 1])
    with left:
        f = D["finance"].copy()
        fig = go.Figure()
        for metric, label, color in [("net_revenue", "Net revenue", COLORS["blue"]), ("variable_contribution", "Variable contribution", COLORS["teal"]), ("contribution_margin", "Contribution after fixed cost", COLORS["orange"])]:
            fig.add_trace(go.Bar(name=label, x=f["daypart"].str.title(), y=f[metric], marker_color=color))
        fig.update_layout(barmode="group", title="Day vs night totals (INR)", yaxis_title="INR")
        chart(fig)
    with right:
        fig = px.bar(f, x="daypart", y="margin_per_order", color="daypart", color_discrete_map={"day": COLORS["blue"], "night": COLORS["orange"]}, text_auto=".1f", title="Contribution per order (INR)")
        fig.add_hline(y=0, line_color=COLORS["navy"], line_width=1)
        fig.update_xaxes(title="")
        chart(fig)
    st.subheader("Weekly contribution")
    w = D["weekly"].copy()
    weeks = sorted(w["week"].astype(str).unique())
    week_bounds = st.select_slider("ISO week range", options=weeks, value=(weeks[0], weeks[-1])) if len(weeks) > 1 else None
    if week_bounds:
        w = filter_week_range(w, week_bounds[0], week_bounds[1])
    if w.empty:
        st.info("No weekly profitability rows are available for this selection.")
    else:
        fig = px.line(w, x="week", y="contribution_margin", markers=True, title="Contribution margin by ISO week", labels={"week": "ISO week", "contribution_margin": "Contribution (INR)"})
        fig.add_hline(y=0, line_dash="dash", line_color=COLORS["red"])
        chart(fig, 320)
    st.caption("Weekly totals include day and night orders. Night fixed store costs follow the enabled store-night calendar.")

with experiment_tab:
    st.subheader("Customer-randomized free-delivery test")
    st.caption("Primary comparison is intent-to-treat: all assigned customers remain in each denominator, including zero-order users.")
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Night orders / assigned user", f"{exp['groups'][0]['night_orders_per_assigned']:.3f} to {exp['groups'][1]['night_orders_per_assigned']:.3f}")
    e2.metric("Night-order lift", f"{exp['relative_lift']:.1%}", f"95% CI {effect_ci[0]:.3f} to {effect_ci[1]:.3f}")
    e3.metric("Variable contribution effect / user", money(exp["combined_variable_contribution_per_assigned_effect"], 2), f"95% CI {money(var['ci95'][0], 2)} to {money(var['ci95'][1], 2)}")
    e4.metric("Assigned users", f"{sum(g['assigned_users'] for g in exp['groups']):,}", f"SRM p={exp['sample_ratio']['p_value']:.3f}")
    groups = pd.DataFrame(exp["groups"])
    groups = groups.rename(columns={"group": "arm", "night_orders_per_assigned": "Night orders / user", "day_orders_per_assigned": "Day orders / user", "variable_contribution_per_assigned": "Variable contribution / user"})
    selected = st.selectbox("Experiment outcome", ["Night orders / user", "Day orders / user", "Variable contribution / user"])
    fig = px.bar(groups, x="arm", y=selected, color="arm", color_discrete_map={"control": COLORS["blue"], "free_delivery": COLORS["teal"]}, text_auto=".2f", title=f"{selected}: control vs free delivery")
    chart(fig, 310)
    st.markdown("**Interpretation:** The night-order effect is positive, while variable contribution per assigned user falls. Common fixed store cost is not incremental treatment cost. The unadjusted assigned-customer ITT is primary; CUPED and city results below are sensitivity/exploratory views.")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Exploratory city effects")
        c = D["city_exp"].sort_values("absolute_effect")
        fig = go.Figure(go.Bar(x=c["absolute_effect"], y=c["city"], orientation="h", marker_color=COLORS["teal"], error_x=dict(type="data", symmetric=False, array=c["ci95_high"]-c["absolute_effect"], arrayminus=c["absolute_effect"]-c["ci95_low"])))
        fig.update_layout(title="Night orders per assigned user: effect and 95% CI", xaxis_title="Treatment minus control", yaxis_title="")
        chart(fig, 290)
        st.caption("Exploratory subgroup estimates; p-values are unadjusted and not a basis for city rollout claims.")
    with c2:
        st.markdown("##### Novelty sensitivity")
        n = D["novelty"].copy()
        fig = go.Figure(go.Bar(x=n["window"], y=n["early_minus_later_effect_per_user_day"], marker_color=COLORS["orange"], error_y=dict(type="data", symmetric=False, array=n["bootstrap_ci95_high"]-n["early_minus_later_effect_per_user_day"], arrayminus=n["early_minus_later_effect_per_user_day"]-n["bootstrap_ci95_low"])))
        fig.add_hline(y=0, line_dash="dash", line_color=COLORS["navy"])
        fig.update_layout(title="Early minus later effect per user-day", yaxis_title="Orders / user / day")
        chart(fig, 290)
        st.caption("Overlapping windows; exploratory, unadjusted comparisons. Intervals crossing zero do not establish absence of novelty.")
    with st.expander("CUPED sensitivity and expanded balance"):
        st.dataframe(D["cuped"], hide_index=True, width="stretch")
        st.dataframe(D["balance"].sort_values("abs_smd", ascending=False), hide_index=True, width="stretch")

with city_tab:
    st.subheader("City and store economics")
    st.caption("These are descriptive operating comparisons. Break-even holds observed unit variable contribution constant; it is not a demand forecast.")
    city_options = ["All cities"] + sorted(D["city_be"]["city"].dropna().astype(str).str.strip().unique().tolist())
    selected_city = st.selectbox("Filter city and store views", city_options)
    cities = filter_city(D["city_be"], selected_city).sort_values("night_contribution_margin_per_order")
    city_detail = filter_city(D["city"], selected_city)
    if cities.empty:
        st.info("No city break-even data is available for this selection.")
    else:
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Observed night orders", x=cities["city"], y=cities["actual_night_orders"], marker_color=COLORS["blue"]))
        fig.add_trace(go.Bar(name="Additional orders to break even", x=cities["city"], y=cities["required_additional_orders"], marker_color=COLORS["orange"]))
        fig.update_layout(barmode="group", title="Observed volume and break-even gap", yaxis_title="Orders across observed period")
        chart(fig)
        be_table = cities[["city", "actual_night_orders", "night_contribution_margin_per_order", "break_even_orders", "required_additional_orders", "required_volume_improvement_pct"]].rename(columns={"night_contribution_margin_per_order": "Night CM / order (INR)", "actual_night_orders": "Night orders", "break_even_orders": "Break-even orders", "required_additional_orders": "Additional orders", "required_volume_improvement_pct": "Volume increase (%)"})
        be_table["Night CM / order (INR)"] = be_table["Night CM / order (INR)"].map(lambda x: money(x, 2))
        be_table["Volume increase (%)"] = be_table["Volume increase (%)"].map(lambda x: f"{x:.1f}%")
        st.dataframe(be_table, hide_index=True, width="stretch")
    if city_detail.empty:
        st.info("No city profitability rows are available for this selection.")
    else:
        st.markdown("##### City totals (descriptive)")
        city_cols = ["city", "orders", "gross_gmv", "night_fixed_expected", "night_contribution", "day_contribution", "total_contribution"]
        city_table = format_money_columns(city_detail[city_cols], ["gross_gmv", "night_fixed_expected", "night_contribution", "day_contribution", "total_contribution"])
        st.dataframe(city_table, hide_index=True, width="stretch")
    stores = D["store"].copy()
    stores = filter_city(stores, selected_city)
    st.markdown("##### Store performance (descriptive)")
    if stores.empty:
        st.info("No stores are available for this city selection.")
    else:
        store_table = stores[["store_id", "city", "orders", "night_fixed_expected", "night_contribution", "total_contribution"]].sort_values("night_contribution")
        store_table = format_money_columns(store_table, ["night_fixed_expected", "night_contribution", "total_contribution"])
        st.dataframe(store_table, hide_index=True, width="stretch")
    sb = D["store_be"].copy()
    if selected_city != "All cities":
        city_store_ids = set(stores["store_id"])
        sb = sb[sb["store_id"].isin(city_store_ids)]
    sb["operating_date"] = pd.to_datetime(sb["operating_date"], errors="coerce")
    st.markdown("##### Store-night break-even attainment")
    if sb.empty:
        st.info("No store-night rows are available for this city selection.")
    else:
        st.metric("Store-nights at break-even", f"{int(sb['break_even_achieved'].astype(bool).sum()):,} / {len(sb):,}")
        fig = px.histogram(sb, x="actual_orders", color="break_even_achieved", nbins=28, barmode="overlay", opacity=.75, title="Night orders per store-night", color_discrete_map={True: COLORS["teal"], False: COLORS["orange"]}, labels={"actual_orders": "Orders", "break_even_achieved": "Break-even met"})
        chart(fig, 300)

with ops_tab:
    st.subheader("Operating patterns")
    h = D["hourly"].copy()
    l, r = st.columns(2)
    with l:
        fig = px.bar(h, x="local_hour", y="orders", color="orders", color_continuous_scale="Teal", title="Delivered orders by local hour", labels={"local_hour": "IST hour", "orders": "Orders"})
        chart(fig, 320)
    with r:
        fig = px.bar(h, x="local_hour", y="contribution_margin", color="contribution_margin", color_continuous_scale="RdYlGn", title="Contribution by local hour (INR)", labels={"local_hour": "IST hour", "contribution_margin": "Contribution (INR)"})
        fig.add_hline(y=0, line_color=COLORS["navy"])
        chart(fig, 320)
    st.subheader("Weekly cohort retention")
    if D["retention"].empty:
        st.info("No weekly retention cohorts are available.")
    else:
        heat = D["retention"].set_index("cohort_week")
        fig = px.imshow(heat, aspect="auto", color_continuous_scale="Teal", zmin=0, zmax=1, labels={"x": "Activity week", "y": "Cohort week", "color": "Retention"}, title="Share of cohort active in each week")
        chart(fig, 480)
    st.caption("Retention is descriptive weekly activity among observed customers. Later cohorts have fewer observable weeks.")

with scenarios_tab:
    try:
        render_simulator(csv("night_scenario_baseline.csv"), chart, money, COLORS)
    except (FileNotFoundError, pd.errors.EmptyDataError, ValueError, KeyError) as exc:
        st.error(f"Simulator baseline unavailable: {exc}. Run the analytical pipeline.")
    st.divider()
    st.subheader("Independent-input financial sensitivity")
    st.caption("Hypothetical scenarios vary volume, AOV, rider cost, and fixed cost independently. Hold three factors fixed to compare the saved output grid across the fourth. This is not a forecast and does not model demand elasticity.")
    s = D["sensitivity"].copy()
    factor_labels = {"volume_multiplier": "Order volume", "aov_multiplier": "AOV", "rider_cost_multiplier": "Rider cost", "fixed_cost_multiplier": "Fixed cost"}
    factors = list(factor_labels)
    varying = st.selectbox("Vary one factor", factors, format_func=lambda x: factor_labels[x])
    fixed_values = {}
    controls = st.columns(3)
    for position, factor in enumerate(f for f in factors if f != varying):
        options = sorted(s[factor].dropna().unique().tolist())
        fixed_values[factor] = controls[position].selectbox(f"Hold {factor_labels[factor].lower()} at", options, index=options.index(1.0) if 1.0 in options else 0, format_func=lambda x: f"{x:.2g}x")
    scenario_view = scenario_slice(s, varying, fixed_values)
    if scenario_view.empty:
        st.info("No saved scenarios match this combination of fixed factors.")
    else:
        fig = px.line(scenario_view, x=varying, y="contribution_margin", markers=True, text="contribution_margin", title=f"Contribution (INR) as {factor_labels[varying].lower()} changes", labels={varying: factor_labels[varying], "contribution_margin": "Contribution (INR)"})
        fig.update_traces(texttemplate="INR %{y:,.0f}", textposition="top center")
        fig.add_hline(y=0, line_dash="dash", line_color=COLORS["navy"])
        chart(fig, 390)
    if scenario_view.empty:
        st.caption("Choose another combination of fixed scenario factors to see saved outcomes.")
    else:
        lows, highs = scenario_view.loc[scenario_view.contribution_margin.idxmin()], scenario_view.loc[scenario_view.contribution_margin.idxmax()]
        a, b, c = st.columns(3)
        a.metric("Contribution range", f"{money(lows.contribution_margin)} to {money(highs.contribution_margin)}")
        b.metric("Lowest point", f"{lows[varying]:.2g}x {factor_labels[varying].lower()}")
        c.metric("Highest point", f"{highs[varying]:.2g}x {factor_labels[varying].lower()}")
    scenario_table = scenario_view.copy()
    scenario_table = format_money_columns(scenario_table, ["variable_contribution", "fixed_cost", "contribution_margin"])
    if scenario_table.empty:
        st.info("No scenario rows to display.")
    else:
        st.dataframe(scenario_table, hide_index=True, width="stretch")

with quality_tab:
    st.subheader("Pipeline and reconciliation checks")
    q1, q2, q3 = st.columns(3)
    q1.metric("SQL / Pandas questions", f"{int(D['reconciliation'].validation_status.eq('PASS').sum())} / {len(D['reconciliation'])} pass")
    q2.metric("Delivered orders", f"{int(D['cleaning'].loc[D['cleaning'].stage.eq('delivered_non_test'), 'rows'].iloc[0]):,}")
    q3.metric("Assigned users with zero orders", f"{D['integrity']['assigned_users_with_zero_post_launch_orders']:,}")
    st.markdown("##### Cleaning reconciliation")
    st.dataframe(D["cleaning"], hide_index=True, width="stretch")
    st.markdown("##### SQL and Pandas parity")
    st.dataframe(D["reconciliation"], hide_index=True, width="stretch")
    st.markdown("##### Fixed-cost reconciliation")
    st.json(D["fixed"])
    st.markdown("##### Assignment integrity")
    st.json(D["integrity"])

st.divider()
st.caption("Source: local generated aggregate outputs under `outputs/`. Monetary values are INR. Night = 00:00 inclusive to 04:00 exclusive IST. Customer-grain exports and the SQLite database are not loaded by this dashboard.")
