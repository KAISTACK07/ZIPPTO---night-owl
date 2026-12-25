import pandas as pd
import numpy as np
import math


def financial_summary(orders, store_nights, stores):
    frame=orders.copy()
    frame["daypart"]=frame.is_night.map({True:"night",False:"day"})
    fixed_zero=float(store_nights.loc[store_nights.orders.eq(0),"fixed_cost"].sum())
    summary=frame.groupby("daypart").agg(orders=("order_id","nunique"),gross_gmv=("gmv","sum"),discounts=("discount","sum"),delivery_fees=("delivery_fee","sum"),net_revenue=("net_revenue","sum"),rider_cost=("rider_cost","sum"),packaging_cost=("packaging_cost","sum"),variable_contribution=("variable_contribution","sum"),allocated_fixed_store_cost=("fixed_store_cost_per_order","sum"),contribution_margin=("contribution_margin","sum")).reset_index()
    night=summary.daypart.eq("night")
    summary.loc[night,"contribution_margin"]-=fixed_zero
    summary["fixed_store_cost"] = summary.allocated_fixed_store_cost
    summary.loc[night,"fixed_store_cost"] += fixed_zero
    summary["margin_per_order"]=summary.contribution_margin/summary.orders
    summary["aov"]=summary.gross_gmv/summary.orders
    summary["fixed_zero_order_store_cost"]=[fixed_zero if d=="night" else 0.0 for d in summary.daypart]
    order_dates=frame.loc[frame.is_night].groupby("store_id").created_at_ist.nunique()
    enabled=stores[stores.night_enabled.astype(str).str.casefold().isin(["true","1","yes"])].set_index("store_id")
    expected=store_nights.groupby("store_id").size()
    sold=frame[frame.is_night].groupby("store_id").size()
    utilisation=pd.DataFrame({"enabled_store_nights":expected,"orders":sold}).fillna(0).reset_index()
    utilisation["orders_per_enabled_night"]=utilisation.orders/utilisation.enabled_store_nights
    utilisation=utilisation.merge(stores[["store_id","city"]],on="store_id",how="left",validate="one_to_one")
    return summary,utilisation


def customer_refund_rates(orders):
    frame=orders.copy()
    frame["refund_rate_pct"]=(-frame.refund_gmv/frame.gmv)*100
    return frame.groupby("is_night").agg(gmv=("gmv","sum"),refund_gmv=("refund_gmv","sum")).assign(refund_rate_pct=lambda x:-100*x.refund_gmv/x.gmv).reset_index()


def break_even_by_store_night(orders, store_nights):
    night=orders.loc[orders.is_night].groupby(["store_id",orders.created_at_ist.dt.normalize()]).agg(actual_orders=("order_id","nunique"),variable_contribution=("variable_contribution","sum"),variable_contribution_per_order=("variable_contribution","mean")).reset_index().rename(columns={"created_at_ist":"operating_date"})
    result=store_nights.merge(night,on=["store_id","operating_date"],how="left",validate="one_to_one").fillna({"actual_orders":0,"variable_contribution":0})
    result["break_even_orders"]=(result.fixed_cost/result.variable_contribution_per_order.where(result.variable_contribution_per_order.gt(0))).apply(lambda x: math.ceil(x) if pd.notna(x) else pd.NA)
    result["volume_gap_orders"]=result.actual_orders-result.break_even_orders
    result["break_even_achieved"]=result.volume_gap_orders.ge(0).fillna(False)
    return result


def city_profitability(orders, calendar, stores):
    frame=orders.copy()
    frame["daypart"]=frame.is_night.map({True:"night",False:"day"})
    metrics=frame.groupby("city").agg(orders=("order_id","nunique"),gross_gmv=("gmv","sum"),net_revenue=("net_revenue","sum"),variable_contribution=("variable_contribution","sum"),allocated_night_fixed=("fixed_store_cost_per_order","sum")).reset_index()
    fixed=calendar.merge(stores[["store_id","city"]],on="store_id",validate="many_to_one").groupby("city").fixed_cost.sum().rename("night_fixed_expected")
    result=metrics.merge(fixed,on="city",how="left",validate="one_to_one").fillna({"night_fixed_expected":0})
    night_variable=frame[frame.is_night].groupby("city").variable_contribution.sum()
    day_variable=frame[~frame.is_night].groupby("city").variable_contribution.sum()
    result["night_contribution"]=result.city.map(night_variable).fillna(0)-result.night_fixed_expected
    result["day_contribution"]=result.city.map(day_variable).fillna(0)
    result["total_contribution"]=result.night_contribution+result.day_contribution
    return result


def store_profitability(orders, calendar, stores):
    frame=orders.copy()
    metrics=frame.groupby(["store_id","city"]).agg(orders=("order_id","nunique"),gross_gmv=("gmv","sum"),net_revenue=("net_revenue","sum"),variable_contribution=("variable_contribution","sum"),allocated_night_fixed=("fixed_store_cost_per_order","sum")).reset_index()
    fixed=calendar.groupby("store_id").agg(enabled_store_nights=("fixed_cost","size"),night_fixed_expected=("fixed_cost","sum"))
    result=stores[["store_id","city","night_enabled"]].merge(metrics,on=["store_id","city"],how="left",validate="one_to_one").merge(fixed,on="store_id",how="left",validate="one_to_one").fillna(0)
    night_variable=frame[frame.is_night].groupby("store_id").variable_contribution.sum()
    day_variable=frame[~frame.is_night].groupby("store_id").variable_contribution.sum()
    result["night_contribution"]=result.store_id.map(night_variable).fillna(0)-result.night_fixed_expected
    result["day_contribution"]=result.store_id.map(day_variable).fillna(0)
    result["total_contribution"]=result.night_contribution+result.day_contribution
    return result


def fixed_cost_reconciliation(orders, calendar):
    expected=float(calendar.fixed_cost.sum())
    allocated=float(orders.fixed_store_cost_per_order.sum())
    unallocated=float(calendar.loc[calendar.orders.eq(0),"fixed_cost"].sum())
    return {"expected_fixed_store_cost":expected,"allocated_to_orders":allocated,"unallocated_zero_order_store_nights":unallocated,"reconciled_total":allocated+unallocated,"difference":expected-allocated-unallocated}


def hourly_performance(orders):
    return orders.groupby("local_hour",as_index=False).agg(orders=("order_id","nunique"),gmv=("gmv","sum"),net_revenue=("net_revenue","sum"),variable_contribution=("variable_contribution","sum"),fixed_night_cost=("fixed_store_cost_per_order","sum"),contribution_margin=("contribution_margin","sum"))


def weekly_performance(orders, calendar):
    frame=orders.copy(); frame["week"]=frame.created_at_ist.dt.strftime("%G-W%V")
    observed=frame.groupby("week",as_index=False).agg(orders=("order_id","nunique"),gmv=("gmv","sum"),net_revenue=("net_revenue","sum"),variable_contribution=("variable_contribution","sum"),allocated_fixed=("fixed_store_cost_per_order","sum"))
    night_dates=calendar.copy(); night_dates["week"]=night_dates.operating_date.dt.strftime("%G-W%V")
    fixed=night_dates.groupby("week",as_index=False).fixed_cost.sum().rename(columns={"fixed_cost":"night_fixed_expected"})
    result=observed.merge(fixed,on="week",how="left",validate="one_to_one").fillna({"night_fixed_expected":0})
    result["contribution_margin"]=result.variable_contribution-result.night_fixed_expected
    return result


def city_break_even(orders, calendar, stores):
    night=orders.loc[orders.is_night].groupby("city").agg(actual_night_orders=("order_id","nunique"),variable_contribution=("variable_contribution","sum"))
    fixed=calendar.merge(stores[["store_id","city"]],on="store_id",validate="many_to_one").groupby("city").fixed_cost.sum().rename("fixed_cost")
    result=fixed.to_frame().join(night).fillna({"actual_night_orders":0,"variable_contribution":0})
    result["variable_contribution_per_order"]=result.variable_contribution.div(result.actual_night_orders.where(result.actual_night_orders.gt(0)))
    result["break_even_orders"]=(result.fixed_cost/result.variable_contribution_per_order.where(result.variable_contribution_per_order.gt(0))).apply(lambda x:math.ceil(x) if pd.notna(x) else pd.NA)
    result["required_additional_orders"]=(result.break_even_orders-result.actual_night_orders).clip(lower=0)
    result["required_volume_improvement_pct"]=100*result.required_additional_orders.div(result.actual_night_orders.where(result.actual_night_orders.gt(0)))
    result["night_contribution_margin_per_order"]=(result.variable_contribution-result.fixed_cost).div(result.actual_night_orders.where(result.actual_night_orders.gt(0)))
    return result.reset_index()


def financial_sensitivity(orders, calendar, costs, volume_multipliers=(.75,1,1.25,1.5), aov_multipliers=(.9,1,1.1), rider_cost_multipliers=(.8,1,1.2), fixed_cost_multipliers=(.8,1,1.2)):
    night=orders.loc[orders.is_night]
    gross=float(night.gmv.sum()); discounts=float(night.discount.sum()); fees=float(night.delivery_fee.sum())
    riders=float(night.rider_cost.sum()); packaging=float(night.packaging_cost.sum()); fixed=float(calendar.fixed_cost.sum())
    gm=float(costs["gross_margin_on_goods"]); rows=[]
    for volume in volume_multipliers:
        for aov in aov_multipliers:
            for rider_mult in rider_cost_multipliers:
                for fixed_mult in fixed_cost_multipliers:
                    goods_revenue=gm*(gross-discounts)*aov*volume
                    delivery_revenue=fees*volume
                    rider_expense=riders*rider_mult*volume
                    packaging_expense=packaging*volume
                    fixed_expense=fixed*fixed_mult
                    variable=goods_revenue+delivery_revenue-rider_expense-packaging_expense
                    cm=variable-fixed_expense
                    unit_variable=variable/(night.order_id.nunique()*volume) if len(night) else np.nan
                    needed=fixed_expense/unit_variable if unit_variable>0 else np.nan
                    required=needed/night.order_id.nunique() if len(night) and pd.notna(needed) else np.nan
                    rows.append({"volume_multiplier":volume,"aov_multiplier":aov,"rider_cost_multiplier":rider_mult,"fixed_cost_multiplier":fixed_mult,"scenario_night_orders":night.order_id.nunique()*volume,"variable_contribution":variable,"fixed_cost":fixed_expense,"contribution_margin":cm,"required_volume_multiplier_for_break_even":required,"scenario_type":"hypothetical; independent inputs; no demand elasticity assumed"})
    return pd.DataFrame(rows)
