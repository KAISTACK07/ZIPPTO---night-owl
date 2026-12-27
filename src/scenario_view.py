"""Streamlit scenario controls and decision-support visualizations."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.scenario import ScenarioInputs, baseline_for_city, calculate, single_lever_thresholds

CONTROLS = (
    ("volume", "Night order volume change (%)", -100, 200),
    ("aov", "AOV change (%)", -50, 100),
    ("rider", "Rider cost per order change (%)", -100, 100),
    ("fixed", "Fixed operating cost change (%)", -100, 100),
)


def _reset():
    for name, *_ in CONTROLS:
        st.session_state[f"sim_{name}"] = 0


def _fmt(value, money, decimals=0, currency=False):
    if value is None or pd.isna(value):
        return "N/A"
    if currency:
        return money(value, decimals)
    return f"{value:,.{decimals}f}"


def render_simulator(frame, chart, money, colors):
    st.subheader("Profitability simulator")
    st.caption("Test changes against the observed night shift. Inputs vary independently, with no demand forecast.")
    scope, reset = st.columns([3,1], vertical_alignment="bottom")
    city = scope.selectbox("Simulator scope", ["All cities"] + sorted(frame.city.unique().tolist()), key="sim_city")
    baseline = baseline_for_city(frame, city)
    reset.button("Reset scenario inputs", on_click=_reset, width="stretch")
    columns = st.columns(2)
    changes = {}
    for index, (name, label, lower, upper) in enumerate(CONTROLS):
        changes[name] = columns[index % 2].slider(label, lower, upper, 0, step=1, key=f"sim_{name}")
    inputs = ScenarioInputs(**{key: 1 + value / 100 for key, value in changes.items()})
    observed, scenario = calculate(baseline), calculate(baseline, inputs)
    status_message = f"{city} · {scenario['status']} · {money(scenario['contribution_margin'])} contribution"
    if scenario["status"] == "Loss-making":
        with st.container(key="scenario-loss-status"):
            st.warning(status_message)
    elif scenario["status"] == "Profitable":
        st.success(status_message)
    else:
        st.info(status_message)
    first = st.columns(3)
    second = st.columns(3)
    for column, (key, name, decimals, currency) in zip(first + second, [
        ("orders", "Scenario night orders", 0, False),
        ("net_gmv", "Scenario net GMV", 0, True),
        ("contribution_margin", "Scenario contribution", 0, True),
        ("variable_contribution_per_order", "Variable contribution / order", 2, True),
        ("fixed_cost", "Fixed operating costs", 0, True),
        ("contribution_per_order", "Contribution / order", 2, True),
    ]):
        current, base = scenario[key], observed[key]
        delta = None
        if current is not None and base is not None and round(current - base, decimals):
            sign = "+" if current > base else "-"
            delta = sign + _fmt(abs(current - base), money, decimals, currency)
        tone = "neutral"
        if key in {"contribution_margin", "contribution_per_order"} and current is not None:
            tone = "loss" if current < 0 else "gain" if current > 0 else "neutral"
        with column, st.container(key=f"scenario-metric-{key}-{tone}"):
            st.metric(name, _fmt(current, money, decimals, currency), delta=delta,
                      delta_color="off" if key in {"orders", "fixed_cost", "net_gmv"} else "normal")
    st.caption("Changes are relative to observed results. Net GMV deducts refunds. The contribution formula excludes refunds.")

    if scenario["orders"] == 0:
        st.caption("At zero orders, the variable margin shown is for one hypothetical order. Actual contribution per order is undefined.")
    left, right = st.columns(2)
    with left:
        fig = go.Figure(go.Waterfall(
            measure=["relative"] * 5 + ["total"],
            x=["Goods revenue", "Delivery fees", "Rider costs", "Packaging", "Fixed costs", "Contribution"],
            y=[scenario["goods_revenue"], scenario["delivery_fees"], -scenario["rider_cost"],
               -scenario["packaging_cost"], -scenario["fixed_cost"], scenario["contribution_margin"]],
            increasing={"marker": {"color": colors["teal"]}},
            decreasing={"marker": {"color": colors["red"]}},
            totals={"marker": {"color": colors["navy"]}},
            hovertemplate="%{x}: INR %{y:,.2f}<extra></extra>",
        ))
        fig.update_layout(title="Contribution breakdown (INR)", yaxis_title="INR")
        chart(fig, 370)
    with right:
        needed = scenario["break_even_orders"]
        fig = go.Figure(go.Bar(x=["Observed orders", "Scenario orders"] + (["Break-even orders"] if needed is not None else []),
                             y=[observed["orders"], scenario["orders"]] + ([needed] if needed is not None else []),
                             marker_color=[colors["blue"], colors["teal"], colors["orange"]],
                             hovertemplate="%{x}: %{y:,.1f}<extra></extra>"))
        fig.update_layout(title="Orders needed to break even", yaxis_title="Orders")
        chart(fig, 370)
        if needed is None:
            st.warning("No finite positive-volume break-even is supported by these unit economics.")
        else:
            st.caption(f"Additional orders above scenario volume: {scenario['additional_orders']:,.1f}. Break-even requirement is rounded up to whole orders.")

    st.markdown("##### What would it take to break even?")
    st.caption("Each threshold changes only one lever from its current scenario setting. Values are percentages of the current setting, not percentage points from the original baseline. N/A means infeasible or undefined.")
    thresholds = single_lever_thresholds(baseline, inputs)
    for column, (key, label) in zip(st.columns(4), [
        ("volume_increase_pct", "Additional volume"),
        ("aov_increase_pct", "Additional AOV"),
        ("rider_reduction_pct", "Rider cost reduction"),
        ("fixed_reduction_pct", "Fixed cost reduction"),
    ]):
        value = thresholds[key]
        column.metric(label, f"{value:.1f}%" if value is not None else "N/A")

    st.markdown("##### Volume and AOV sensitivity")
    st.caption("Rider and fixed costs use the selected settings. The cross marks your inputs on the grid.")
    volumes = np.linspace(-100, 200, 31)
    aovs = np.linspace(-50, 100, 31)
    z = [[calculate(baseline, ScenarioInputs(1 + v / 100, 1 + a / 100, inputs.rider, inputs.fixed))["contribution_margin"]
          for v in volumes] for a in aovs]
    heat = go.Figure(go.Heatmap(x=volumes, y=aovs, z=z, colorscale=[[0, colors["red"]], [.5, "#F1F5F9"], [1, colors["teal"]]],
                              zmid=0, colorbar={"title": "INR"},
                              hovertemplate="Volume %{x:+.0f}%<br>AOV %{y:+.0f}%<br>Contribution INR %{z:,.0f}<extra></extra>"))
    heat.add_trace(go.Scatter(x=[changes["volume"]], y=[changes["aov"]], mode="markers",
                             marker={"color": colors["navy"], "symbol": "x", "size": 13}, name="Selected scenario"))
    heat.update_layout(title="Contribution (INR)", xaxis_title="Volume change (%)", yaxis_title="AOV change (%)")
    chart(heat, 440)

    st.markdown("##### Individual lever impact")
    st.caption("Each row applies just that selected input change to the observed baseline. These effects need not sum to the combined result because volume interacts with the other inputs.")
    isolated = []
    for key, label, *_ in CONTROLS:
        result = calculate(baseline, ScenarioInputs(**{key: getattr(inputs, key)}))
        isolated.append({"Input": label.removesuffix(" change (%)"), "Change": f"{changes[key]:+d}%",
                         "Contribution (INR)": result["contribution_margin"],
                         "Difference from observed (INR)": result["contribution_margin"] - observed["contribution_margin"]})
    isolated.append({"Input": "Combined scenario", "Change": "All selected inputs",
                     "Contribution (INR)": scenario["contribution_margin"],
                     "Difference from observed (INR)": scenario["contribution_margin"] - observed["contribution_margin"]})
    st.dataframe(pd.DataFrame(isolated).style.format({"Contribution (INR)": "{:,.0f}", "Difference from observed (INR)": "{:+,.0f}"}), hide_index=True, width="stretch")

    st.markdown("##### City comparison at the same settings")
    city_rows = []
    for name in sorted(frame.city.unique()):
        base = baseline_for_city(frame, name)
        result = calculate(base, inputs)
        city_rows.append({"City": name, "Contribution (INR)": result["contribution_margin"],
                          "Break-even orders": result["break_even_orders"], "Additional orders": result["additional_orders"],
                          "Status": result["status"]})
    st.dataframe(pd.DataFrame(city_rows).style.format({"Contribution (INR)": "{:,.0f}", "Break-even orders": "{:,.0f}", "Additional orders": "{:,.1f}"}, na_rep="N/A"), hide_index=True, width="stretch")
    st.caption("The network break-even calculation pools unit economics using current order mix; individual city requirements may differ.")

    with st.expander("Full baseline and scenario comparison", expanded=True):
        rows = []
        for key, label, currency, decimals in [
            ("orders", "Night orders", False, 1), ("gross_gmv", "Gross GMV", True, 2),
            ("refund_gmv", "Signed refund GMV", True, 2), ("net_gmv", "Net GMV (refund-adjusted)", True, 2),
            ("discounts", "Discounts", True, 2), ("net_revenue", "Net revenue", True, 2),
            ("rider_cost", "Rider costs", True, 2), ("packaging_cost", "Packaging costs", True, 2),
            ("variable_contribution", "Total variable contribution", True, 2),
            ("variable_contribution_per_order", "Variable contribution / order", True, 2),
            ("fixed_cost", "Fixed operating costs", True, 2), ("contribution_margin", "Total contribution", True, 2),
            ("contribution_per_order", "Contribution / order", True, 2),
            ("break_even_orders", "Break-even order volume", False, 0),
            ("additional_orders", "Additional orders to break even", False, 1),
        ]:
            old, new = observed[key], scenario[key]
            delta = new-old if old is not None and new is not None else None
            rows.append({"Metric": label, "Observed": _fmt(old, money, decimals, currency),
                         "Scenario": _fmt(new, money, decimals, currency), "Change": _fmt(delta, money, decimals, currency)})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Projected orders may be fractional expected counts. Delivery fee and packaging per order, gross margin rate, discount and refund proportions, and operating-period duration are held constant.")
    return city, changes, observed["contribution_margin"], scenario["contribution_margin"]
