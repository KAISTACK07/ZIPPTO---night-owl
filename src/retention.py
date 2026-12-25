import pandas as pd


def _cutoff(value):
    timestamp=pd.Timestamp(value)
    return timestamp.tz_localize("Asia/Kolkata") if timestamp.tzinfo is None else timestamp.tz_convert("Asia/Kolkata")


def customer_features(orders, cutoff, customers=None):
    """Build point-in-time features from events strictly before cutoff."""
    cutoff=_cutoff(cutoff)
    history=orders.loc[orders.created_at_ist.lt(cutoff)].copy()
    if customers is not None:
        base=customers[["customer_id"]].drop_duplicates()
    else:
        base=orders[["customer_id"]].drop_duplicates()
    history["is_night"]=history.created_at_ist.dt.hour.lt(4)
    history["day_order_flag"]=~history.is_night
    stats=history.groupby("customer_id").agg(order_frequency=("order_id","nunique"),last_order_at=("created_at_ist","max"),spending_gmv=("gmv","sum"),discount_spend=("discount","sum"),refunded_gmv=("refund_gmv","sum"),average_delivery_minutes=("delivered_minutes","mean"),on_time_rate=("on_time","mean"),night_orders=("is_night","sum"),day_orders=("day_order_flag","sum"),average_order_value=("gmv","mean"))
    result=base.merge(stats,left_on="customer_id",right_index=True,how="left",validate="one_to_one")
    result["order_frequency"]=result.order_frequency.fillna(0).astype(int)
    result["recency_days"]=(cutoff-result.last_order_at).dt.total_seconds()/86400
    result["discount_dependency"]=result.discount_spend.div(result.spending_gmv.where(result.spending_gmv.ne(0)))
    for col in ["spending_gmv","discount_spend","refunded_gmv","night_orders"]:
        result[col]=result[col].fillna(0)
    result["observation_cutoff"]=cutoff
    return result


def future_labels(orders, cutoff, horizon_days, customers=None):
    """Return outcomes in [cutoff, cutoff+horizon), separate from features."""
    if horizon_days<=0:
        raise ValueError("horizon_days must be positive")
    cutoff=_cutoff(cutoff); end=cutoff+pd.Timedelta(days=horizon_days)
    base=(customers if customers is not None else orders[["customer_id"]].drop_duplicates())[["customer_id"]].drop_duplicates()
    future=orders.loc[orders.created_at_ist.ge(cutoff)&orders.created_at_ist.lt(end)]
    labels=future.groupby("customer_id").agg(future_orders=("order_id","nunique"),future_gmv=("gmv","sum"))
    result=base.merge(labels,left_on="customer_id",right_index=True,how="left",validate="one_to_one").fillna({"future_orders":0,"future_gmv":0})
    result["future_repeat"] = result.future_orders.ge(2)
    result["label_start"]=cutoff; result["label_end_exclusive"]=end
    return result


def weekly_retention(orders, customers=None):
    frame=orders.copy()
    frame["week"]=frame.created_at_ist.dt.strftime("%G-W%V")
    first=frame.groupby("customer_id").week.min().rename("cohort_week")
    frame=frame.join(first,on="customer_id")
    counts=frame.groupby(["cohort_week","week"],as_index=False).customer_id.nunique().rename(columns={"customer_id":"active_customers"})
    cohort_sizes=first.value_counts().rename("cohort_size")
    counts=counts.join(cohort_sizes,on="cohort_week")
    counts["retention_rate"]=counts.active_customers/counts.cohort_size
    return counts


def weekly_retention_matrix(orders):
    long=weekly_retention(orders)
    return long.pivot(index="cohort_week",columns="week",values="retention_rate").sort_index(axis=1)


def customer_analytics(orders, customers, cutoff):
    cutoff=_cutoff(cutoff)
    history=orders.loc[orders.created_at_ist.lt(cutoff)].copy()
    history["night"]=history.created_at_ist.dt.hour.lt(4)
    grouped=history.groupby("customer_id").agg(order_frequency=("order_id","nunique"),spending_gmv=("gmv","sum"),discount_spend=("discount","sum"),refund_gmv=("refund_gmv","sum"),average_delivery_minutes=("delivered_minutes","mean"),on_time_rate=("on_time","mean"),day_orders=("night",lambda x:int((~x).sum())),night_orders=("night","sum"),average_basket_gmv=("gmv","mean"),last_order_at=("created_at_ist","max"))
    result=customers[["customer_id"]].drop_duplicates().merge(grouped,left_on="customer_id",right_index=True,how="left",validate="one_to_one")
    result["recency_days"]=(cutoff-result.last_order_at).dt.total_seconds()/86400
    result["discount_dependency"]=result.discount_spend.div(result.spending_gmv.where(result.spending_gmv.ne(0)))
    result["night_repeat"] = result.night_orders.fillna(0).ge(2)
    return result


def customer_night_repeat(orders):
    counts=orders.loc[orders.is_night].groupby("customer_id").order_id.nunique()
    return float(counts.ge(2).mean()) if len(counts) else float("nan")
