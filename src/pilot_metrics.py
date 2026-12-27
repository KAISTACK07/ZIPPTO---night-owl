"""Published summaries for the eight-week pilot. Customer identifiers stay local."""
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import norm

from src.config import LAUNCH_AT


def pilot_orders(orders):
    times = pd.to_datetime(orders.created_at_ist, utc=True).dt.tz_convert("Asia/Kolkata")
    post = orders.loc[times >= pd.Timestamp(LAUNCH_AT)].copy()
    post["week"] = times.loc[post.index].dt.strftime("%G-W%V")
    return post


def kpi_slices(orders, assignments):
    data = pilot_orders(orders).merge(assignments[["customer_id", "experiment_group"]],
                                      on="customer_id", how="left", validate="many_to_one")
    data["arm"] = data.experiment_group.fillna("Unassigned")
    data["band"] = np.where(data.local_hour < 4, "Night", "Day")
    # Each selectable scope gets its own distinct-buyer denominator.
    frames = []
    for place, week, band, arm in product(
        [[], ["city"], ["city", "store_id"]], [[], ["week"]], [[], ["band"]], [[], ["arm"]]
    ):
        keys = place + week + band + arm
        buyers = data.groupby(keys + ["customer_id"], as_index=False).agg(
            orders=("gmv", "size"), gmv=("gmv", "sum"), margin=("contribution_margin", "sum"),
            on_time=("on_time", "sum"))
        buyers["purchasers"] = 1
        buyers["repeaters"] = buyers.orders.ge(2).astype(int)
        totals = ["orders", "gmv", "margin", "on_time", "purchasers", "repeaters"]
        grouped = (buyers.groupby(keys, as_index=False)[totals].sum() if keys
                   else buyers[totals].sum().to_frame().T)
        for key in ["city", "store_id", "week", "band", "arm"]:
            if key not in keys:
                grouped[key] = "All"
        frames.append(grouped)
    result = pd.concat(frames, ignore_index=True)
    return result.loc[result.purchasers.ge(20)].reset_index(drop=True)


def secondary_outcomes(orders, assignments):
    post = pilot_orders(orders)
    rows = []
    for scope, sample in [("Night", post[post.local_hour.lt(4)]), ("All hours", post)]:
        sums = sample.groupby("customer_id").gmv.agg(["size", "sum"])
        users = assignments[["customer_id", "experiment_group"]].join(
            sums, on="customer_id", validate="one_to_one").fillna({"size": 0, "sum": 0})
        for metric in ["Conversion", "AOV"]:
            estimates, variances = [], []
            for arm in ["control", "free_delivery"]:
                group = users[users.experiment_group.eq(arm)]
                y = group["sum"] if metric == "AOV" else 100 * group["size"].gt(0)
                x = group["size"] if metric == "AOV" else pd.Series(1., index=group.index)
                ratio = y.sum() / x.sum() if x.sum() else np.nan
                estimates.append(ratio)
                variances.append(((y-ratio*x)/x.mean()).var(ddof=1)/len(group))
            delta = estimates[1] - estimates[0]
            se = np.sqrt(sum(variances))
            rows.append(dict(scope=scope, metric=metric, control=estimates[0], free_delivery=estimates[1],
                             difference=delta, low=delta-1.96*se, high=delta+1.96*se,
                             p_value=2*norm.sf(abs(delta/se)) if se > 0 else np.nan))
    return pd.DataFrame(rows)
