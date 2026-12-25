import pandas as pd


def summarize_orders(orders, keys):
    return orders.groupby(keys, dropna=False).agg(order_count=("order_id","nunique"), gross_gmv=("gmv","sum"), discounts=("discount","sum"), delivery_fees=("delivery_fee","sum"), revenue=("net_revenue","sum"), rider_costs=("rider_cost","sum"), packaging_costs=("packaging_cost","sum"), on_time_rate=("on_time","mean")).reset_index()


def customer_night_repeat(orders):
    counts = orders.loc[orders.is_night].groupby("customer_id").order_id.nunique()
    return float(counts.ge(2).mean()) if len(counts) else float("nan")


def customer_features(orders, cutoff):
    cutoff = pd.Timestamp(cutoff)
    eligible = orders[orders.created_at_ist.lt(cutoff)].copy()
    grouped = eligible.groupby("customer_id").agg(order_frequency=("order_id","nunique"), last_order=("created_at_ist","max"), spending=("gmv","sum"), discounts=("discount","sum"), refunded_gmv=("refund_gmv","sum"))
    grouped["recency_days"] = (cutoff-grouped.last_order).dt.total_seconds()/86400
    return grouped.reset_index()


def weekly_retention(orders):
    frame=orders.copy()
    frame["week"]=frame.created_at_ist.dt.to_period("W-SUN").dt.start_time
    first=frame.groupby("customer_id").week.min().rename("cohort")
    frame=frame.join(first,on="customer_id")
    return frame.groupby(["cohort","week"]).customer_id.nunique().rename("active_customers").reset_index()
