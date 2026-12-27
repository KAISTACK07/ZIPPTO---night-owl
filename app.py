from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from src.interface import COLORS, TABS, header, heading, banner, recommendation, highlights, trend, city_gaps, night_weeks, chart
from src.scenario_view import render_simulator
from src.assistant import answer, evidence
from src.responsible_ai import load_reports, model_evidence, render_review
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
st.set_page_config(page_title="Zippto Night Owl | Live Demo", page_icon="🌙", layout="wide", initial_sidebar_state="collapsed")


PILOT_DEFAULTS = {"pilot_city": "All", "pilot_week": "All", "pilot_band": "Night",
                  "pilot_arm": "All", "pilot_store": "All"}


def reset_pilot_filters():
    st.session_state.update(PILOT_DEFAULTS)


def reset_pilot_store():
    st.session_state["pilot_store"] = "All"


@st.cache_data(show_spinner=False)
def csv(name: str) -> pd.DataFrame:
    return load_aggregate_csv(OUT, name)


@st.cache_data(show_spinner=False)
def json_file(name: str) -> dict:
    return load_aggregate_json(OUT, name)


def money(value: float, decimals: int = 0) -> str:
    sign = "−" if value < 0 else ""
    integer, dot, fraction = f"{abs(value):.{decimals}f}".partition(".")
    groups = [integer[-3:]]
    prefix = integer[:-3]
    while prefix:
        groups.insert(0, prefix[-2:])
        prefix = prefix[:-2]
    return f"{sign}₹{','.join(groups)}{dot}{fraction}"


def format_money_columns(frame: pd.DataFrame, columns: list[str], decimals: int = 0) -> pd.DataFrame:
    formatted = frame.copy()
    for column in columns:
        if column in formatted:
            formatted[column] = formatted[column].map(lambda value: "" if pd.isna(value) else money(float(value), decimals))
    return formatted


def load_all() -> dict:
    needed = {
        "finance": "financial_summary.csv", "weekly": "weekly_profitability.csv",
        "hourly": "hourly_performance.csv", "hourly_week": "hourly_weekly_metrics.csv", "city": "city_profitability.csv",
        "city_be": "city_break_even.csv", "store": "store_profitability.csv",
        "store_be": "store_night_break_even.csv", "util": "store_utilisation.csv",
        "retention": "weekly_retention_cohort_matrix.csv", "sensitivity": "financial_sensitivity.csv",
        "balance": "experiment_balance.csv", "novelty": "novelty_sensitivity.csv",
        "city_exp": "experiment_city_heterogeneity.csv", "cuped": "experiment_cuped_sensitivity.csv",
        "reconciliation": "sql_pandas_reconciliation.csv", "cleaning": "cleaning_reconciliation.csv",
        "pilot": "pilot_kpis.csv", "secondary": "experiment_secondary.csv",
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
except (FileNotFoundError, pd.errors.EmptyDataError, json.JSONDecodeError, ValueError):
    st.error("Dashboard data is unavailable or incomplete. Please contact the dashboard owner.")
    st.stop()

dates = pd.to_datetime(D["store_be"]["operating_date"])
period = f"{dates.min():%d %b} – {dates.max():%d %b %Y}"
assistant_panel, exports = header()

finance = D["finance"].set_index("daypart")
night = finance.loc["night"]
exp = D["experiment"]
effect_ci = exp["ci95_customer_bootstrap"]
var = exp["bootstrap_effects"]["variable_contribution"]
kpis = dashboard_kpis(D["finance"], D["answers"], exp, D["fixed"])
with exports:
    st.markdown("### Aggregate downloads")
    download_name = st.selectbox("Choose an output", list(DOWNLOADS))
    filename, kind = DOWNLOADS[download_name]
    download_data = load_aggregate_json(OUT, filename) if kind == "json" else csv_download_bytes(load_aggregate_csv(OUT, filename))
    if kind == "json":
        download_data = json.dumps(download_data, indent=2).encode("utf-8")
    st.download_button("Download selected output", data=download_data, file_name=filename, mime="application/json" if kind == "json" else "text/csv", width="stretch")
    st.caption("Downloads contain full aggregate summaries and are not changed by page filters. Customer-level exports and the local SQLite database are not available here.")

overview, experiment_tab, city_tab, ops_tab, scenarios_tab, quality_tab, ai_tab = st.tabs(TABS, key="sections")

with overview:
    sb = D["store_be"]
    banner(period, D["city_be"].city.nunique(), sb.store_id.nunique())
    closest = D["city_be"].nsmallest(1, "required_volume_improvement_pct").iloc[0]
    recommendation(closest, kpis, money)
    for key, value in PILOT_DEFAULTS.items():
        st.session_state.setdefault(key, value)
    with st.container(key="pilot-explorer"):
        with st.container(horizontal=True, vertical_alignment="center", key="pilot-heading"):
            st.subheader("Explore pilot KPIs")
            st.button("Reset filters", key="reset_pilot", icon=":material/restart_alt:",
                      on_click=reset_pilot_filters)
        st.caption("28 Sep – 22 Nov 2026 · Delivered orders · Filters apply together")
        slices = D["pilot"]
        with st.container(key="pilot-filters"):
            a, b, c, d, e = st.columns([1.05, 1, 1.18, 1.15, 1])
            city = a.selectbox("KPI city", ["All"] + sorted(set(slices.city) - {"All"}),
                               key="pilot_city", on_change=reset_pilot_store,
                               format_func=lambda x: "All cities" if x == "All" else x)
            week = b.selectbox("KPI ISO week", ["All"] + sorted(set(slices.week) - {"All"}),
                               key="pilot_week", format_func=lambda x: "All weeks" if x == "All" else x)
            band = c.selectbox("Hour band (IST)", ["All", "Night", "Day"], key="pilot_band",
                               format_func=lambda x: {"All":"All hours", "Night":"00:00–04:00", "Day":"04:00–24:00"}[x])
            arm = d.selectbox("Experiment group", ["All", "control", "free_delivery", "Unassigned"],
                              key="pilot_arm",
                              format_func=lambda x: {"All":"All customers","control":"Control","free_delivery":"Free delivery","Unassigned":"Unassigned"}[x])
            store_options = sorted(set(slices.loc[slices.city.eq(city), "store_id"]) - {"All"})
            store = e.selectbox("KPI store drill-down", ["All"] + store_options,
                                key="pilot_store", disabled=not store_options,
                                format_func=lambda x: "All stores" if x == "All" else x)
        if city == "All":
            st.caption("Select a city to explore its stores.")
        selected = slices.loc[slices.city.eq(city) & slices.store_id.eq(store) &
                              slices.week.eq(week) & slices.band.eq(band) & slices.arm.eq(arm)]
        if selected.empty:
            st.info("No published KPI for this selection (empty or fewer than 20 buyers).")
        else:
            row = selected.iloc[0]
            with st.container(key="pilot-metrics"):
                k = st.columns(3) + st.columns(3)
                k[0].metric("Delivered orders in selection", f"{row.orders:,.0f}")
                k[1].metric("Gross GMV", money(row.gmv))
                k[2].metric("AOV", money(row.gmv / row.orders, 2))
                tone = "loss" if row.margin < 0 else "gain" if row.margin > 0 else "neutral"
                with k[3], st.container(key=f"pilot-margin-{tone}"):
                    st.metric("Margin per order", money(row.margin / row.orders, 2),
                              help="Contribution after allocated night-store costs per delivered order.")
                k[4].metric("Repeat rate", f"{row.repeaters / row.purchasers:.2%}")
                k[5].metric("On-time %", f"{row.on_time / row.orders:.2%}")
        st.caption("Repeat rate = buyers with ≥2 delivered orders divided by distinct buyers in this exact selection. Margin includes allocated night fixed costs. Gross GMV is before refunds. Experiment-group views are descriptive.")
    heading("Across the night network", "All cities · all eight pilot weeks · independent of the filters above")
    series = night_weeks(D["hourly_week"], D["weekly"])
    highlights(night, kpis, series, money)
    with st.container(key="overview-charts"):
        left, right = st.columns([1.35, 1])
        with left, st.container(key="trends"):
            trend(series, money)
        with right, st.container(key="markets"):
            city_gaps(D["city_be"])
    with st.expander("View weekly night figures"):
        records = series.copy()
        records["Week starting"] = records.start.dt.strftime("%d %b %Y")
        records["Night share"] = records.share.map(lambda value: f"{value:.2f}%")
        records["Contribution"] = records.contribution.map(lambda value: money(value, 2))
        records["Per order"] = records.unit.map(lambda value: money(value, 2))
        st.dataframe(records[["Week starting", "orders", "Night share", "Contribution", "Per order"]]
                     .rename(columns={"orders": "Night orders"}), hide_index=True, width="stretch")
    left, right = st.columns([1.35, 1])
    with left, st.container(key="unit"):
        st.markdown("#### Where the margin goes")
        st.caption("Average contribution per night delivery")
        unit=night.variable_contribution/night.orders
        fixed=night.fixed_store_cost/night.orders
        fig=go.Figure(go.Waterfall(x=["Before fixed costs","Store cost","Net margin"], y=[unit,-fixed,0],
            measure=["relative","relative","total"],text=[money(v,2) for v in (unit,-fixed,unit-fixed)],
            textposition="outside", increasing_marker_color=COLORS["teal"], decreasing_marker_color=COLORS["red"],
            totals_marker_color=COLORS["navy"],hovertemplate="%{text}<extra></extra>"))
        fig.update_yaxes(tickprefix="₹",range=[min(0,unit-fixed)-20,max(unit,0)+20])
        chart(fig,245)

        st.caption(f"{sb.break_even_achieved.sum():,} of {len(sb):,} store-nights covered fixed costs.")
    with right, st.container(key="decision"):
        st.markdown("#### Evidence & next steps")
        st.write("Explore the randomized offer results in **Experiment**, or test cost and demand assumptions in **Scenarios**.")
        st.link_button("Read the final report", "https://github.com/KAISTACK07/ZIPPTO---night-owl/blob/main/reports/Zippto_Night_Owl_Final_Report.pdf", icon=":material/description:", width="stretch")
        st.link_button("View the CFO memo", "https://github.com/KAISTACK07/ZIPPTO---night-owl/blob/main/reports/Zippto_Night_Owl_CFO_Memo.pdf", icon=":material/business_center:", width="stretch")
        st.link_button("Review indexed SQL evidence", "https://github.com/KAISTACK07/ZIPPTO---night-owl/blob/main/reports/Zippto_Night_Owl_SQL_Evidence.pdf", icon=":material/database:", width="stretch")
    st.caption(f"Night metrics cover the launch period shown above. Across all 16 weeks, Zippto delivered {kpis['delivered_orders']:,} orders.")
    with st.expander("Compare day and night economics across all 16 weeks"):
        f = D["finance"].copy()
        f["Daypart"] = f.daypart.str.title()
        f["Delivered orders"] = f.orders.map(lambda n: f"{n:,}")
        for key, label in [("net_revenue","Revenue"),("variable_contribution","Variable CM"),("contribution_margin","Total CM"),("margin_per_order","CM per order")]:
            f[label] = f[key].map(lambda x: money(x,2))
        st.dataframe(f[["Daypart","Delivered orders","Revenue","Variable CM","Total CM","CM per order"]], hide_index=True, width="stretch")
    heading("Weekly contribution across all hours", "Select a range to compare the weeks before and after the night launch.")
    w = D["weekly"].copy()
    weeks = sorted(w["week"].astype(str).unique())
    week_bounds = st.select_slider("ISO week range", options=weeks, value=(weeks[0], weeks[-1])) if len(weeks) > 1 else None
    if week_bounds:
        w = filter_week_range(w, week_bounds[0], week_bounds[1])
    if w.empty:
        st.info("No weekly profitability rows are available for this selection.")
    else:
        fig = px.line(w, x="week", y="contribution_margin", markers=True, color_discrete_sequence=[COLORS["blue"]], labels={"week": "ISO week", "contribution_margin": "Contribution (INR)"})
        fig.add_hline(y=0, line_dash="dash", line_color=COLORS["red"])
        chart(fig, 320)
    st.caption("Weekly totals include day and night orders. Night fixed store costs follow the enabled store-night calendar.")

with experiment_tab:
    heading("Free delivery experiment", "The offer increased night orders but reduced contribution. The randomized comparison includes every assigned customer, even those who placed no orders.")
    with st.container(key="experiment-headlines"):
        e1, e2, e3, e4 = st.columns(4)
        e1.metric("Night orders per assigned user", f"{exp['groups'][0]['night_orders_per_assigned']:.3f} → {exp['groups'][1]['night_orders_per_assigned']:.3f}")
        with e2, st.container(key="experiment-volume"):
            st.metric("Night-order lift", f"{exp['relative_lift']:.3%}")
        with e3, st.container(key="experiment-loss"):
            st.metric("Variable contribution effect / user", money(exp["combined_variable_contribution_per_assigned_effect"], 2))
        e4.metric("Assigned users", f"{sum(g['assigned_users'] for g in exp['groups']):,}")
    st.caption(f"95% bootstrap intervals per assigned customer · Night orders {effect_ci[0]:+.3f} to {effect_ci[1]:+.3f} · Combined variable contribution {money(var['ci95'][0],2)} to {money(var['ci95'][1],2)} · Sample ratio check p = {exp['sample_ratio']['p_value']:.3f}")
    st.info("Recommendation: keep the current delivery fee. Test a more targeted offer using incremental contribution per assigned customer as the financial outcome.")
    st.subheader("Conversion and basket-value inference")
    secondary = D["secondary"].copy()
    secondary["Metric"] = secondary.scope + " · " + secondary.metric.map({"Conversion":"Conversion (%)","AOV":"AOV (INR)"})
    secondary["95% CI"] = secondary.apply(lambda r: f"[{r.low:+.3f}, {r.high:+.3f}]", axis=1)
    st.dataframe(secondary[["Metric","control","free_delivery","difference","95% CI","p_value"]]
                 .rename(columns={"control":"Control","free_delivery":"Free delivery","difference":"Difference","p_value":"Two-sided p"})
                 .style.format({"Control":"{:.3f}","Free delivery":"{:.3f}","Difference":"{:+.3f}","Two-sided p":"{:.4g}"}), hide_index=True)
    st.caption("Customer-level normal approximation, 95% intervals. Conversion uses all assigned customers. AOV is the ratio of gross GMV to delivered orders, with customer-clustered ratio linearization including zero-order customers. Conversion differences are percentage points. Secondary outcomes are exploratory, without multiplicity adjustment.")
    groups = pd.DataFrame(exp["groups"])
    groups = groups.rename(columns={"group": "arm", "night_orders_per_assigned": "Night orders / user", "day_orders_per_assigned": "Day orders / user", "variable_contribution_per_assigned": "Variable contribution / user"})
    selected = st.selectbox("Experiment outcome", ["Night orders / user", "Day orders / user", "Variable contribution / user"])
    fig = px.bar(groups, x="arm", y=selected, color="arm", color_discrete_map={"control": COLORS["blue"], "free_delivery": COLORS["red"]}, text_auto=".2f", title=f"{selected}: control vs free delivery")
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
    heading("City and store economics", "Compare delivered orders with the volume needed to cover store costs at current margins.")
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
    heading("Operations and retention", "Compare demand and contribution by local hour across all 16 weeks. Night delivery began on 28 September.")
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
    simulator_context = None
    try:
        simulator_context = render_simulator(csv("night_scenario_baseline.csv"), chart, money, COLORS)
    except (FileNotFoundError, pd.errors.EmptyDataError, ValueError, KeyError):
        st.error("Simulator data is unavailable. Please contact the dashboard owner.")
    with st.expander("Compare the 108 saved network scenarios"):
        st.caption("This separate comparison uses all cities and its own controls.")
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
    heading("Data quality", "Trace the delivered order count and compare the SQL results with independent Pandas calculations.")
    q1, q2, q3 = st.columns(3)
    q1.metric("SQL / Pandas questions", f"{int(D['reconciliation'].validation_status.eq('PASS').sum())} / {len(D['reconciliation'])} pass")
    q2.metric("Delivered orders", f"{int(D['cleaning'].loc[D['cleaning'].stage.eq('delivered_non_test'), 'rows'].iloc[0]):,}")
    q3.metric("Assigned users with zero orders", f"{D['integrity']['assigned_users_with_zero_post_launch_orders']:,}")
    st.markdown("##### Cleaning reconciliation")
    st.dataframe(D["cleaning"], hide_index=True, width="stretch")
    st.markdown("##### SQL and Pandas parity")
    st.dataframe(D["reconciliation"], hide_index=True, width="stretch")
    st.markdown("##### Fixed-cost reconciliation")
    st.caption("Fixed costs reconcile." if kpis["fixed_cost_reconciled"] else "Review the fixed-cost difference.")
    with st.expander("View cost reconciliation details"):
        st.json(D["fixed"])
    st.markdown("##### Assignment integrity")
    with st.expander("View assignment checks"):
        st.json(D["integrity"])

ai_cards = {}
with ai_tab:
    try:
        review = load_reports()
        render_review(review, chart)
        ai_cards = model_evidence(review)
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        st.warning("The repeat-order reports are missing or inconsistent. Regenerate the offline evaluation to view this section.")

with assistant_panel:
    st.markdown("### Ask Night Owl")
    st.caption("Ask about the pilot, a city or your current scenario.")
    # Public demos stay offline even if the host has a shared API credential.
    key = os.getenv("OPENAI_API_KEY") if os.getenv("NIGHT_OWL_ENABLE_OPENAI") == "1" else None
    online = False
    if key:
        online = st.toggle("Use OpenAI to interpret my question", value=False)
        st.caption("Online mode sends your question and available topic names to OpenAI. Leave out personal details and secrets.")
    else:
        st.caption("Free mode · The dashboard server matches your question to published results without sending it to an AI provider. Please leave out personal details.")
    examples = ["Why is Hyderabad losing money?", "Should we roll out free delivery?", "Which city is closest to break-even?"]
    if ai_cards:
        examples.append("Can we trust the model?")
    if simulator_context:
        examples.append("Explain my current scenario")
    question = None
    with st.expander("Suggested questions", expanded=not st.session_state.get("owl_history")):
        for example in examples:
            if st.button(example, width="stretch"):
                question = example
    with st.form("ask_night_owl", clear_on_submit=True):
        typed = st.text_input("Your question", placeholder="How much more volume would cover fixed costs?", max_chars=350)
        ask, clear = st.columns([3, 1])
        if ask.form_submit_button("Ask Night Owl", type="primary", width="stretch"):
            question = typed.strip()
        if clear.form_submit_button("Clear history", width="stretch"):
            st.session_state.pop("owl_history", None)
    history = st.session_state.setdefault("owl_history", [])
    if question:
        with st.spinner("Looking up evidence…"):
            cards = evidence(D, money, simulator_context) | ai_cards
            mode, results = answer(question, cards, key if online else None)
        history.insert(0, (question if results else None, mode, results))
        del history[5:]
    for prompt, mode, results in history:
        if prompt:
            with st.chat_message("user"):
                st.text(prompt)
        with st.chat_message("assistant"):
            if not results:
                st.info("No matching evidence. Try a suggested question or ask about night profitability, repeat rates or stores.")
            for title, body, source in results:
                st.markdown(f"**{title}**")
                st.write(body)
                st.caption(f"Source · {source}")
            st.caption(mode)

st.divider()
st.caption("Zippto  ·  Night Owl     /     All amounts in INR. Select Export for the complete aggregate tables.")
