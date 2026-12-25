import pandas as pd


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
