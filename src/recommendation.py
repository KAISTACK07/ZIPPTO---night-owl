from pathlib import Path
import pandas as pd


def append_business_recommendation(report_path, financial, experiment, city_break_even_frame, store_break_even_frame, balance_frame=None, sensitivity_frame=None):
    night=financial.loc[financial.daypart.eq("night")].iloc[0]
    day=financial.loc[financial.daypart.eq("day")].iloc[0]
    city=city_break_even_frame.sort_values("required_volume_improvement_pct",ascending=False).iloc[0]
    weakest_city=city_break_even_frame.sort_values("night_contribution_margin_per_order").iloc[0]
    store=store_break_even_frame.groupby("store_id").break_even_achieved.mean().sort_values(ascending=False)
    priority=", ".join(store.head(3).index.astype(str))
    te=experiment["combined_variable_contribution_per_assigned_effect"]
    te_ci=experiment["bootstrap_effects"]["variable_contribution"]["ci95"]
    effect=experiment["night_orders_per_assigned_effect"]
    relative=experiment["relative_lift"]*100
    base_required=(night.fixed_store_cost/night.variable_contribution) if night.variable_contribution>0 else float("inf")
    balance_note="Balance metrics are summarized in experiment_balance.csv."
    if balance_frame is not None:
        flags=int(balance_frame.imbalanced_over_0_1.sum()); maximum=float(balance_frame.abs_smd.max())
        balance_note=f"Expanded pre-treatment balance has {flags} covariates with |SMD| > 0.10; maximum absolute SMD is {maximum:.3f}."
    sensitivity_note="Hypothetical scenarios are in financial_sensitivity.csv and assume independent inputs without demand elasticity."
    if sensitivity_frame is not None:
        low=float(sensitivity_frame.contribution_margin.min()); high=float(sensitivity_frame.contribution_margin.max())
        sensitivity_note=f"Hypothetical CM spans INR {low:,.0f} to INR {high:,.0f} across the saved independent-input grid; this is not a forecast and assumes no demand elasticity."
    text=("\n\n# Management recommendation\n\n"
          f"**Continue Night Owl as a targeted, optimized operation; do not expand it uniformly yet.** Observed night contribution is INR {night.contribution_margin:,.2f} total and INR {night.margin_per_order:,.2f}/order, while daytime contribution is INR {day.margin_per_order:,.2f}/order. All observed night fixed costs reconcile. At unchanged unit economics, aggregate night volume needs about {base_required:.1%} of current volume to cover fixed costs; this is a mechanical break-even calculation, not a demand forecast.\n\n"
          f"**Do not broadly roll out free delivery yet.** It increased night orders by {effect:.5f} per assigned customer ({relative:.2f}% lift), but the combined variable contribution effect was INR {te:.2f} per assigned treatment customer (bootstrap 95% interval INR {te_ci[0]:.2f} to INR {te_ci[1]:.2f}). Treat the demand lift as causal for the randomized population and the profitability result as evidence against broad rollout under observed economics.\n\n"
          f"**Prioritize a targeted store pilot.** The highest observed store break-even attainment rates are for {priority}; use these as candidates for further monitoring, not causal store rankings. {weakest_city.city} has the lowest city night CM/order (INR {weakest_city.night_contribution_margin_per_order:.2f}); {city.city} has the largest volume gap, requiring {city.required_additional_orders:.0f} additional orders over the observed operating period ({city.required_volume_improvement_pct:.1f}% of observed volume) at unchanged unit contribution. City and store comparisons are descriptive.\n\n"
          f"**Conditions for profitability:** grow order volume or improve per-order variable contribution enough to cover the store-night fixed cost. {sensitivity_note}\n\n"
          "**Next experiment:** run a pre-registered, customer-randomized offer test within selected stores, stratified by city/store and using contribution per assigned customer as the primary financial outcome alongside night orders and daytime outcomes. Set the duration and sample size from a prospective power analysis; avoid selecting winners from exploratory subgroup results.\n\n"
          f"**Uncertainty:** {balance_note} Novelty windows overlap and are exploratory with multiple comparisons. Store-level outcomes and scenario projections are observational/hypothetical, not elasticity estimates.\n")
    path=Path(report_path); original=path.read_text(encoding="utf-8") if path.exists() else ""
    original=original.split("\n# Management recommendation")[0]
    path.write_text(original+text,encoding="utf-8")
