import pandas as pd
from .config import LAUNCH_AT


def store_night_calendar(stores, start=None, end=None):
    launch = pd.Timestamp(LAUNCH_AT).tz_convert("Asia/Kolkata") if start is None else pd.Timestamp(start)
    if launch.tzinfo is None:
        launch = launch.tz_localize("Asia/Kolkata")
    else:
        launch = launch.tz_convert("Asia/Kolkata")
    end_date = pd.Timestamp.now(tz="Asia/Kolkata").normalize() if end is None else pd.Timestamp(end)
    if end_date.tzinfo is None:
        end_date = end_date.tz_localize("Asia/Kolkata")
    else:
        end_date = end_date.tz_convert("Asia/Kolkata")
    enabled = stores[stores.night_enabled.astype(str).str.casefold().isin(["true", "1", "yes"])]
    days = pd.date_range(launch.normalize(), end_date, freq="D", tz="Asia/Kolkata")
    return pd.MultiIndex.from_product([enabled.store_id, days], names=["store_id", "operating_date"]).to_frame(index=False)


def order_economics(orders, costs, hourly_costs):
    frame = orders.copy()
    frame["local_hour"] = frame.created_at_ist.map(lambda x: x.hour)
    rider = hourly_costs.set_index("hour").rider_cost_per_order
    frame["rider_cost"] = frame.local_hour.map(rider)
    frame["net_revenue"] = costs["gross_margin_on_goods"] * (frame.gmv-frame.discount) + frame.delivery_fee
    frame["packaging_cost"] = costs["packaging_cost_per_order"]
    frame["variable_contribution"] = frame.net_revenue-frame.rider_cost-frame.packaging_cost
    return frame


def allocate_night_costs(orders, stores, costs, end=None):
    calendar = store_night_calendar(stores, end=end)
    night = orders[orders.is_night].copy()
    counts = night.groupby(["store_id", night.created_at_ist.dt.normalize()]).size().rename("orders").reset_index().rename(columns={"created_at_ist":"operating_date"})
    calendar = calendar.merge(counts, on=["store_id","operating_date"], how="left", validate="one_to_one").fillna({"orders":0})
    calendar["orders"] = calendar.orders.astype(int)
    fixed = costs["night_store_cost_per_store_per_night_inr"]
    calendar["fixed_cost"] = fixed
    calendar["allocated_per_order"] = calendar.fixed_cost.div(calendar.orders.where(calendar.orders.gt(0)))
    return calendar


def attach_night_fixed_costs(orders, calendar):
    frame=orders.copy()
    frame["operating_date"]=frame.created_at_ist.dt.normalize()
    allocated=calendar.loc[calendar.orders.gt(0),["store_id","operating_date","allocated_per_order"]]
    frame=frame.merge(allocated,on=["store_id","operating_date"],how="left",validate="many_to_one")
    frame["fixed_store_cost_per_order"]=frame.allocated_per_order.where(frame.is_night,0).fillna(0)
    frame["contribution_margin"]=frame.variable_contribution-frame.fixed_store_cost_per_order
    return frame
