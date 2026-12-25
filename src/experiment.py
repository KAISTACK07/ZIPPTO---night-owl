import numpy as np
import pandas as pd
from scipy import stats


def analyze_experiment(assignments, orders, economics, refunds=None):
    assigned=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id")
    valid=orders.merge(assigned,on="customer_id",how="inner",validate="many_to_one")
    launch=pd.Timestamp("2026-09-28T00:00:00+05:30")
    valid=valid[valid.created_at_ist.ge(launch)].copy()
    if "variable_contribution" not in valid.columns:
        valid=valid.merge(economics[["order_id","variable_contribution"]],on="order_id",how="left",validate="one_to_one")
    valid["night_orders"]=valid.is_night.astype(int)
    valid["day_orders"]=(~valid.is_night).astype(int)
    metrics=[]
    customer=assigned.copy()
    for group, members in customer.groupby("experiment_group"):
        ids=set(members.customer_id)
        subset=valid[valid.customer_id.isin(ids)]
        per=subset.groupby("customer_id").agg(night_orders=("night_orders","sum"), day_orders=("day_orders","sum"), all_orders=("order_id","nunique"), gmv=("gmv","sum"), contribution=("contribution_margin","sum"))
        per=members[["customer_id"]].merge(per,left_on="customer_id",right_index=True,how="left").fillna(0)
        metrics.append({"group":group,"assigned_users":len(members),"night_conversion":float(per.night_orders.gt(0).mean()),"night_orders_per_assigned":float(per.night_orders.mean()),"day_orders_per_assigned":float(per.day_orders.mean()),"orders_per_purchaser":float(per.loc[per.all_orders.gt(0),"all_orders"].mean()) if per.all_orders.gt(0).any() else 0,"average_order_value":float(per.gmv.sum()/per.all_orders.sum()) if per.all_orders.sum() else 0,"repeat_rate":float(per.night_orders.ge(2).loc[per.night_orders.gt(0)].mean()) if per.night_orders.gt(0).any() else 0,"contribution_per_assigned":float(per.contribution.mean())})
    summary=pd.DataFrame(metrics).set_index("group")
    treatment=valid[valid.experiment_group.eq("free_delivery")].groupby("customer_id").night_orders.sum()
    control=valid[valid.experiment_group.eq("control")].groupby("customer_id").night_orders.sum()
    treatment=assigned.loc[assigned.experiment_group.eq("free_delivery"),["customer_id"]].merge(treatment.rename("y"),left_on="customer_id",right_index=True,how="left").y.fillna(0).to_numpy()
    control=assigned.loc[assigned.experiment_group.eq("control"),["customer_id"]].merge(control.rename("y"),left_on="customer_id",right_index=True,how="left").y.fillna(0).to_numpy()
    effect=float(treatment.mean()-control.mean()); se=np.sqrt(treatment.var(ddof=1)/len(treatment)+control.var(ddof=1)/len(control))
    rng=np.random.default_rng(2026)
    boot=np.empty(2000)
    for index in range(len(boot)):
        boot[index]=rng.choice(treatment,len(treatment),replace=True).mean()-rng.choice(control,len(control),replace=True).mean()
    ci=np.quantile(boot,[.025,.975])
    day_means=summary.day_orders_per_assigned
    contrib_means=summary.contribution_per_assigned
    weekly=valid.assign(week=valid.created_at_ist.dt.strftime("%G-W%V")).groupby(["week","experiment_group"]).agg(night_orders=("night_orders","sum")).reset_index()
    weekly=weekly.merge(assigned.groupby("experiment_group").size().rename("assigned_users"),on="experiment_group")
    weekly["night_orders_per_assigned"]=weekly.night_orders/weekly.assigned_users
    return {"groups":summary.reset_index().to_dict("records"),"night_orders_per_assigned_effect":effect,"relative_lift":effect/control.mean() if control.mean() else None,"ci95_customer_bootstrap":[float(ci[0]),float(ci[1])],"p_value_welch":float(stats.ttest_ind(treatment,control,equal_var=False).pvalue),"day_orders_per_assigned_effect":float(day_means.get("free_delivery",0)-day_means.get("control",0)),"contribution_per_assigned_effect":float(contrib_means.get("free_delivery",0)-contrib_means.get("control",0)),"estimated_treatment_total_contribution_effect":float((contrib_means.get("free_delivery",0)-contrib_means.get("control",0))*len(treatment)),"weekly":weekly.to_dict("records"),"assigned_customer_denominator":True,"bootstrap_seed":2026,"bootstrap_replicates":2000}
