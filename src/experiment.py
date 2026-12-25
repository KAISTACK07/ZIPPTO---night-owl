import numpy as np
import pandas as pd
from scipy import stats


def analyze_experiment(assignments, orders, economics, refunds=None):
    assigned=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id")
    valid=orders.merge(assigned,on="customer_id",how="inner",validate="many_to_one")
    launch=pd.Timestamp("2026-09-28T00:00:00+05:30")
    valid=valid[valid.created_at_ist.ge(launch)].copy()
    if "contribution_margin" not in valid.columns:
        valid=valid.merge(economics[["order_id","contribution_margin"]],on="order_id",how="left",validate="one_to_one")
    if "variable_contribution" not in valid.columns:
        if {"net_revenue","rider_cost","packaging_cost"}.issubset(valid.columns):
            valid["variable_contribution"]=valid.net_revenue-valid.rider_cost-valid.packaging_cost
        else:
            valid["variable_contribution"]=valid.contribution_margin
    valid["night_orders"]=valid.is_night.astype(int)
    valid["day_orders"]=(~valid.is_night).astype(int)
    valid["week"] = valid.created_at_ist.dt.strftime("%G-W%V")
    metrics=[]
    customer=assigned.copy()
    for group, members in customer.groupby("experiment_group"):
        ids=set(members.customer_id)
        subset=valid[valid.customer_id.isin(ids)]
        subset=subset.copy()
        subset["night_variable_contribution"]=subset.variable_contribution.where(subset.is_night,0)
        subset["day_variable_contribution"]=subset.variable_contribution.where(~subset.is_night,0)
        per=subset.groupby("customer_id").agg(night_orders=("night_orders","sum"), day_orders=("day_orders","sum"), all_orders=("order_id","nunique"), gmv=("gmv","sum"), contribution=("contribution_margin","sum"),night_variable_contribution=("night_variable_contribution","sum"),day_variable_contribution=("day_variable_contribution","sum"),variable_contribution=("variable_contribution","sum"))
        per=members[["customer_id"]].merge(per,left_on="customer_id",right_index=True,how="left").fillna(0)
        metrics.append({"group":group,"assigned_users":len(members),"night_conversion":float(per.night_orders.gt(0).mean()),"night_orders_per_assigned":float(per.night_orders.mean()),"day_orders_per_assigned":float(per.day_orders.mean()),"orders_per_purchaser":float(per.loc[per.all_orders.gt(0),"all_orders"].mean()) if per.all_orders.gt(0).any() else 0,"average_order_value":float(per.gmv.sum()/per.all_orders.sum()) if per.all_orders.sum() else 0,"repeat_rate":float(per.night_orders.ge(2).loc[per.night_orders.gt(0)].mean()) if per.night_orders.gt(0).any() else 0,"contribution_margin_per_assigned":float(per.contribution.mean()),"variable_contribution_per_assigned":float(per.variable_contribution.mean()),"night_variable_contribution_per_assigned":float(per.night_variable_contribution.mean()),"day_variable_contribution_per_assigned":float(per.day_variable_contribution.mean())})
    summary=pd.DataFrame(metrics).set_index("group")
    treatment=valid[valid.experiment_group.eq("free_delivery")].groupby("customer_id").night_orders.sum()
    control=valid[valid.experiment_group.eq("control")].groupby("customer_id").night_orders.sum()
    treatment=assigned.loc[assigned.experiment_group.eq("free_delivery"),["customer_id"]].merge(treatment.rename("y"),left_on="customer_id",right_index=True,how="left").y.fillna(0).to_numpy()
    control=assigned.loc[assigned.experiment_group.eq("control"),["customer_id"]].merge(control.rename("y"),left_on="customer_id",right_index=True,how="left").y.fillna(0).to_numpy()
    effect=float(treatment.mean()-control.mean()); se=np.sqrt(treatment.var(ddof=1)/len(treatment)+control.var(ddof=1)/len(control))
    rng=np.random.default_rng(2026)
    customer_outcomes=valid.groupby("customer_id").agg(night_orders=("night_orders","sum"),day_orders=("day_orders","sum"),variable_contribution=("variable_contribution","sum"),contribution_margin=("contribution_margin","sum"),night_variable_contribution=("variable_contribution",lambda x:float(x[valid.loc[x.index,"is_night"]].sum())),day_variable_contribution=("variable_contribution",lambda x:float(x[~valid.loc[x.index,"is_night"]].sum())))
    customer_outcomes=assigned.merge(customer_outcomes,left_on="customer_id",right_index=True,how="left").fillna(0)
    def customer_arrays(metric):
        return (customer_outcomes.loc[customer_outcomes.experiment_group.eq("free_delivery"),metric].to_numpy(),customer_outcomes.loc[customer_outcomes.experiment_group.eq("control"),metric].to_numpy())
    def bootstrap_effect(metric):
        tx,cx=customer_arrays(metric); samples=np.empty(2000)
        for i in range(len(samples)):
            samples[i]=rng.choice(tx,len(tx),replace=True).mean()-rng.choice(cx,len(cx),replace=True).mean()
        lower=(int(np.count_nonzero(samples<=0))+1)/(len(samples)+1)
        upper=(int(np.count_nonzero(samples>=0))+1)/(len(samples)+1)
        return {"effect":float(tx.mean()-cx.mean()),"ci95":[float(v) for v in np.quantile(samples,[.025,.975])],"bootstrap_p_two_sided":float(min(1,2*min(lower,upper)))}
    effects={metric:bootstrap_effect(metric) for metric in ["night_orders","day_orders","variable_contribution","night_variable_contribution","day_variable_contribution"]}
    ci=effects["night_orders"]["ci95"]
    day_means=summary.day_orders_per_assigned
    contrib_means=summary.variable_contribution_per_assigned
    night_contrib_means=summary.night_variable_contribution_per_assigned
    day_contrib_means=summary.day_variable_contribution_per_assigned
    weekly=valid.groupby(["week","experiment_group"]).agg(night_orders=("night_orders","sum")).reset_index()
    weekly=weekly.merge(assigned.groupby("experiment_group").size().rename("assigned_users"),on="experiment_group")
    weekly["night_orders_per_assigned"]=weekly.night_orders/weekly.assigned_users
    weeks=sorted(valid.week.unique()); early_weeks=set(weeks[:2])
    period_customer=valid.assign(period=np.where(valid.week.isin(early_weeks),"early","later")).groupby(["customer_id","period"]).agg(night_orders=("night_orders","sum")).reset_index()
    wide=assigned.merge(period_customer.pivot(index="customer_id",columns="period",values="night_orders"),left_on="customer_id",right_index=True,how="left").fillna(0)
    for period in ("early","later"):
        if period not in wide.columns:
            wide[period]=0
    def period_effect(period):
        return float(wide.loc[wide.experiment_group.eq("free_delivery"),period].mean()-wide.loc[wide.experiment_group.eq("control"),period].mean()) if period in wide else 0.0
    early_effect=period_effect("early"); later_effect=period_effect("later"); novelty=early_effect-later_effect
    early_t=wide.loc[wide.experiment_group.eq("free_delivery"),"early"].to_numpy(); late_t=wide.loc[wide.experiment_group.eq("free_delivery"),"later"].to_numpy()
    early_c=wide.loc[wide.experiment_group.eq("control"),"early"].to_numpy(); late_c=wide.loc[wide.experiment_group.eq("control"),"later"].to_numpy()
    interaction_boot=np.empty(2000)
    for index in range(len(interaction_boot)):
        tix=rng.integers(0,len(early_t),len(early_t)); cix=rng.integers(0,len(early_c),len(early_c))
        interaction_boot[index]=(early_t[tix].mean()-early_c[cix].mean())-(late_t[tix].mean()-late_c[cix].mean())
    interaction_ci=np.quantile(interaction_boot,[.025,.975])
    interaction_p=float(min(1,2*min((np.count_nonzero(interaction_boot<=0)+1)/(len(interaction_boot)+1),(np.count_nonzero(interaction_boot>=0)+1)/(len(interaction_boot)+1))))
    pre=orders.loc[orders.created_at_ist.lt(launch)].merge(assigned,on="customer_id",how="inner",validate="many_to_one")
    pre_customer=assigned.merge(pre.groupby("customer_id").agg(pre_orders=("order_id","nunique"),pre_gmv=("gmv","sum")),left_on="customer_id",right_index=True,how="left").fillna(0)
    def smd(col):
        treatment_values=pre_customer.loc[pre_customer.experiment_group.eq("free_delivery"),col]
        control_values=pre_customer.loc[pre_customer.experiment_group.eq("control"),col]
        pooled=np.sqrt((treatment_values.var(ddof=1)+control_values.var(ddof=1))/2)
        return float((treatment_values.mean()-control_values.mean())/pooled) if pooled else 0.0
    counts=assigned.experiment_group.value_counts()
    ratio_chi,p_ratio=stats.chisquare(counts.to_numpy(),f_exp=np.repeat(len(assigned)/len(counts),len(counts)))
    day_effect=float(day_means.get("free_delivery",0)-day_means.get("control",0))
    variable_effect=float(contrib_means.get("free_delivery",0)-contrib_means.get("control",0))
    night_variable_effect=float(night_contrib_means.get("free_delivery",0)-night_contrib_means.get("control",0))
    day_variable_effect=float(day_contrib_means.get("free_delivery",0)-day_contrib_means.get("control",0))
    return {"groups":summary.reset_index().to_dict("records"),"sample_ratio":{"observed":counts.to_dict(),"expected_equal":len(assigned)/len(counts),"chi_square":float(ratio_chi),"p_value":float(p_ratio)},"pre_treatment_balance":{"standardized_mean_difference_orders":smd("pre_orders"),"standardized_mean_difference_gmv":smd("pre_gmv")},"night_orders_per_assigned_effect":effect,"relative_lift":effect/control.mean() if control.mean() else None,"ci95_customer_bootstrap":[float(ci[0]),float(ci[1])],"p_value_welch":float(stats.ttest_ind(treatment,control,equal_var=False).pvalue),"bootstrap_effects":effects,"day_orders_per_assigned_effect":day_effect,"night_variable_contribution_per_assigned_effect":night_variable_effect,"day_variable_contribution_per_assigned_effect":day_variable_effect,"combined_variable_contribution_per_assigned_effect":variable_effect,"estimated_treatment_total_variable_contribution_effect":variable_effect*len(treatment),"estimated_treatment_total_contribution_margin_effect_including_allocated_fixed":float((summary.contribution_margin_per_assigned.get("free_delivery",0)-summary.contribution_margin_per_assigned.get("control",0))*len(treatment)),"fixed_store_cost_is_common_cost_not_incremental":True,"weekly":weekly.to_dict("records"),"novelty":{"early_weeks":sorted(early_weeks),"later_weeks":weeks[2:],"early_effect":early_effect,"later_effect":later_effect,"early_minus_later":novelty,"interaction_bootstrap_ci95":[float(interaction_ci[0]),float(interaction_ci[1])],"interaction_bootstrap_p":interaction_p},"assigned_customer_denominator":True,"bootstrap_seed":2026,"bootstrap_replicates":2000}
