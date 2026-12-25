from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
from .cleaning import normalize_timestamp

LAUNCH=pd.Timestamp("2026-09-28T00:00:00+05:30")


def standardized_mean_difference(control, treatment):
    control=pd.Series(control,dtype=float); treatment=pd.Series(treatment,dtype=float)
    pooled=np.sqrt((control.var(ddof=1)+treatment.var(ddof=1))/2)
    if pooled==0:
        return 0.0 if treatment.mean()==control.mean() else float("inf")
    return float((treatment.mean()-control.mean())/pooled)


def pre_treatment_balance(customers, assignments, delivered, refunds, raw_orders):
    assigned=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id")
    if assignments.customer_id.duplicated().any():
        raise ValueError("Experiment assignments contain duplicate customer IDs")
    if not set(assigned.experiment_group).issubset({"control","free_delivery"}):
        raise ValueError("Unexpected experiment group")
    pre=delivered.loc[delivered.created_at_ist.lt(LAUNCH)].merge(assigned,on="customer_id",how="right",validate="many_to_one")
    last=pre.groupby("customer_id").created_at_ist.max()
    aggregate=pre.groupby("customer_id").agg(historical_orders=("order_id","nunique"),historical_gmv=("gmv","sum"),historical_night_orders=("is_night","sum"))
    aggregate["historical_aov"]=aggregate.historical_gmv.div(aggregate.historical_orders.where(aggregate.historical_orders.gt(0)))
    feat=assigned.merge(customers[["customer_id","city","signup_date"]],on="customer_id",how="left",validate="one_to_one").merge(aggregate,left_on="customer_id",right_index=True,how="left",validate="one_to_one")
    feat=feat.merge(last.rename("last_pre_order"),left_on="customer_id",right_index=True,how="left",validate="one_to_one")
    for col in ["historical_orders","historical_gmv","historical_night_orders"]: feat[col]=feat[col].fillna(0)
    feat["historical_aov"]=feat.historical_aov.fillna(0)
    # Use launch date as the common pre-treatment cutoff for tenure and recency.
    feat["tenure_days"]=(LAUNCH.tz_localize(None).normalize()-pd.to_datetime(feat.signup_date)).dt.days
    feat["recency_days"]=(LAUNCH.tz_localize(None).normalize()-pd.to_datetime(feat.last_pre_order,utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)).dt.total_seconds()/86400
    pre_refunds=refunds.loc[refunds.created_at_ist.lt(LAUNCH)].groupby("customer_id").agg(historical_refund_events=("order_id","nunique"),historical_refund_gmv=("gmv",lambda s:-s.sum()))
    feat=feat.merge(pre_refunds,left_on="customer_id",right_index=True,how="left",validate="one_to_one")
    for column in ["historical_refund_events","historical_refund_gmv"]:
        feat[column]=pd.to_numeric(feat[column],errors="coerce").fillna(0)
    cancelled=raw_orders.loc[raw_orders.status.eq("CANCELLED")&~raw_orders.is_test.astype(str).str.casefold().isin(["true","1","yes"])].drop_duplicates("order_id").copy()
    if cancelled.empty:
        cancelled=pd.Series(dtype="int64",name="historical_cancellations")
    else:
        cancelled["created_at_ist"]= [normalize_timestamp(t,s) for t,s in zip(cancelled.created_at,cancelled.source_system)]
        cancelled=cancelled.loc[cancelled.created_at_ist.lt(LAUNCH)].groupby("customer_id").order_id.nunique().rename("historical_cancellations")
    feat=feat.merge(cancelled,left_on="customer_id",right_index=True,how="left",validate="one_to_one").fillna({"historical_cancellations":0})
    numeric=["historical_orders","historical_gmv","historical_aov","historical_night_orders","tenure_days","recency_days","historical_refund_events","historical_refund_gmv","historical_cancellations"]
    rows=[]
    for variable in numeric:
        c=feat.loc[feat.experiment_group.eq("control"),variable]
        t=feat.loc[feat.experiment_group.eq("free_delivery"),variable]
        rows.append({"variable":variable,"type":"numeric","level":"","control_mean":c.mean(),"treatment_mean":t.mean(),"smd":standardized_mean_difference(c,t),"n_control":len(c),"n_treatment":len(t),"missing_control":int(c.isna().sum()),"missing_treatment":int(t.isna().sum())})
    city=feat.city.fillna("Missing").astype(str)
    for level in sorted(city.unique()):
        indicator=city.eq(level)
        c=indicator[feat.experiment_group.eq("control")].astype(float)
        t=indicator[feat.experiment_group.eq("free_delivery")].astype(float)
        rows.append({"variable":"city","type":"categorical_indicator","level":level,"control_mean":c.mean(),"treatment_mean":t.mean(),"smd":standardized_mean_difference(c,t),"n_control":len(c),"n_treatment":len(t),"missing_control":int(feat.loc[feat.experiment_group.eq("control"),"city"].isna().sum()),"missing_treatment":int(feat.loc[feat.experiment_group.eq("free_delivery"),"city"].isna().sum())})
    result=pd.DataFrame(rows); result["abs_smd"]=result.smd.abs(); result["imbalanced_over_0_1"]=result.abs_smd.gt(.1)
    return result,feat


def save_love_plot(balance, path):
    data=balance.sort_values("abs_smd",ascending=True)
    fig,ax=plt.subplots(figsize=(9, max(5, .32*len(data))))
    colors=np.where(data.imbalanced_over_0_1,"#c0392b","#246a8d")
    ax.scatter(data.abs_smd,range(len(data)),c=colors,s=34,zorder=3)
    ax.axvline(.1,color="#c0392b",linestyle="--",linewidth=1.4,label="|SMD| = 0.10")
    ax.set_yticks(range(len(data)),[f"{r.variable}: {r.level}".rstrip(": ") for r in data.itertuples()])
    ax.set_xlabel("Absolute standardized mean difference")
    ax.set_title("Pre-treatment covariate balance by randomized assignment")
    ax.grid(axis="x",alpha=.2); ax.legend(frameon=False); fig.tight_layout()
    Path(path).parent.mkdir(parents=True,exist_ok=True); fig.savefig(path,dpi=180,bbox_inches="tight"); plt.close(fig)


def novelty_sensitivity(assignments, orders, windows=(3,7,14), replicates=1000, seed=2026):
    assigned=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id")
    data=orders.loc[orders.created_at_ist.ge(LAUNCH)].copy()
    end=data.created_at_ist.max()
    duration=(end-LAUNCH).total_seconds()/86400
    days=max(1,int(np.floor(duration))+1)
    data["elapsed_day"]=((data.created_at_ist-LAUNCH).dt.total_seconds()/86400).astype(int)
    rng=np.random.default_rng(seed); rows=[]
    definitions=[(f"{w}_day",w,w) for w in windows if 2*w<=days]
    half=days//2
    if half>0: definitions.append(("equal_halves",half,days-half))
    for label,early_days,later_days in definitions:
        late_start=early_days if label!="equal_halves" else days-later_days
        frame=assigned.copy()
        early=data.loc[data.elapsed_day.lt(early_days)].groupby("customer_id").order_id.nunique()
        late=data.loc[data.elapsed_day.ge(late_start)&data.elapsed_day.lt(late_start+later_days)].groupby("customer_id").order_id.nunique()
        frame["early_rate"]=frame.customer_id.map(early).fillna(0)/early_days
        frame["later_rate"]=frame.customer_id.map(late).fillna(0)/later_days
        def arms(col):
            return (frame.loc[frame.experiment_group.eq("free_delivery"),col].to_numpy(),frame.loc[frame.experiment_group.eq("control"),col].to_numpy())
        et,ec=arms("early_rate"); lt,lc=arms("later_rate")
        early_effect=float(et.mean()-ec.mean()); later_effect=float(lt.mean()-lc.mean()); observed=early_effect-later_effect
        boots=np.empty(replicates)
        for i in range(replicates):
            ti=rng.integers(0,len(et),len(et)); ci=rng.integers(0,len(ec),len(ec))
            boots[i]=(et[ti].mean()-ec[ci].mean())-(lt[ti].mean()-lc[ci].mean())
        low,high=np.quantile(boots,[.025,.975]); p=min(1,2*min((np.count_nonzero(boots<=0)+1)/(replicates+1),(np.count_nonzero(boots>=0)+1)/(replicates+1)))
        rows.append({"window":label,"experiment_days":days,"early_exposure_days":early_days,"later_exposure_days":later_days,"early_effect_orders_per_user_day":early_effect,"later_effect_orders_per_user_day":later_effect,"early_minus_later_effect_per_user_day":observed,"bootstrap_ci95_low":low,"bootstrap_ci95_high":high,"bootstrap_p_two_sided":p,"bootstrap_replicates":replicates,"seed":seed,"multiple_testing_note":"exploratory overlapping windows; p-values are unadjusted"})
    return pd.DataFrame(rows)


def save_novelty_plot(sensitivity,path):
    fig,ax=plt.subplots(figsize=(9,5))
    x=np.arange(len(sensitivity)); y=sensitivity.early_minus_later_effect_per_user_day
    err=np.vstack([y-sensitivity.bootstrap_ci95_low,sensitivity.bootstrap_ci95_high-y])
    ax.errorbar(x,y,yerr=err,fmt="o",capsize=5,color="#175d7a",ecolor="#4b91aa",linewidth=1.7)
    ax.axhline(0,color="#444",linewidth=1,linestyle="--")
    ax.set_xticks(x,sensitivity.window); ax.set_ylabel("Early minus later ITT effect\nnight orders / assigned user / day")
    ax.set_title("Novelty sensitivity across matched exposure windows")
    ax.grid(axis="y",alpha=.2); fig.tight_layout(); Path(path).parent.mkdir(parents=True,exist_ok=True); fig.savefig(path,dpi=180,bbox_inches="tight"); plt.close(fig)


def assignment_integrity(assignments, customers, orders):
    duplicates=assignments.loc[assignments.customer_id.duplicated(keep=False)]
    conflicts=int((duplicates.groupby("customer_id").experiment_group.nunique()>1).sum()) if len(duplicates) else 0
    assigned=set(assignments.customer_id); customer_ids=set(customers.customer_id)
    post=orders.loc[orders.created_at_ist.ge(LAUNCH)]
    timestamp=pd.to_datetime(assignments.assigned_at,errors="coerce")
    return {"assignment_rows":len(assignments),"unique_assigned_customers":assignments.customer_id.nunique(),"duplicate_assignment_rows":int(assignments.customer_id.duplicated().sum()),"conflicting_assignment_customers":conflicts,"unmatched_customer_ids":len(assigned-customer_ids),"unassigned_customers":len(customer_ids-assigned),"assigned_at_min":str(timestamp.min().date()),"assigned_at_max":str(timestamp.max().date()),"assigned_on_launch_date_share":float(timestamp.dt.date.eq(LAUNCH.date()).mean()),"assigned_users_with_zero_post_launch_orders":int(len(assigned-set(post.customer_id)))}


def cuped_sensitivity(assignments, orders, balance_features):
    since=orders.loc[orders.created_at_ist.ge(LAUNCH)].groupby("customer_id").order_id.nunique().rename("post_night_orders")
    if "is_night" in orders:
        since=orders.loc[orders.created_at_ist.ge(LAUNCH)&orders.is_night].groupby("customer_id").order_id.nunique().rename("post_night_orders")
    frame=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id").merge(balance_features[["customer_id","historical_orders"]],on="customer_id",how="left",validate="one_to_one").merge(since,left_on="customer_id",right_index=True,how="left",validate="one_to_one").fillna(0)
    frame["post_night_orders"]=frame.post_night_orders.astype(float)
    x=frame.historical_orders.to_numpy(float); y=frame.post_night_orders.to_numpy(float)
    theta=float(np.cov(y,x,ddof=1)[0,1]/np.var(x,ddof=1)) if np.var(x,ddof=1)>0 else 0.0
    frame["cuped_outcome"]=y-theta*(x-x.mean())
    arms=[]
    for outcome in ["post_night_orders","cuped_outcome"]:
        t=frame.loc[frame.experiment_group.eq("free_delivery"),outcome]; c=frame.loc[frame.experiment_group.eq("control"),outcome]
        estimate=float(t.mean()-c.mean()); se=float(np.sqrt(t.var(ddof=1)/len(t)+c.var(ddof=1)/len(c)))
        p=float(stats.ttest_ind(t,c,equal_var=False).pvalue)
        ci=stats.t.interval(.95,df=max(1,len(t)+len(c)-2),loc=estimate,scale=se)
        arms.append({"method":"unadjusted_itt" if outcome=="post_night_orders" else "cuped_historical_orders","effect":estimate,"ci95_low":float(ci[0]),"ci95_high":float(ci[1]),"p_value":p,"theta":0.0 if outcome=="post_night_orders" else theta,"variance":float((t.var(ddof=1)+c.var(ddof=1))/2)})
    return pd.DataFrame(arms)


def city_experiment_heterogeneity(assignments, orders, customers=None, min_arm=100):
    data=orders.loc[orders.created_at_ist.ge(LAUNCH)&orders.is_night].merge(assignments[["customer_id","experiment_group"]],on="customer_id",how="right",validate="many_to_one")
    rows=[]
    customer_cities=(customers[["customer_id","city"]] if customers is not None else orders[["customer_id","city"]].drop_duplicates("customer_id"))
    for city in sorted(customer_cities.city.dropna().unique()):
        members=assignments[["customer_id","experiment_group"]].merge(customer_cities,on="customer_id",how="left",validate="one_to_one")
        members=members.loc[members.city.eq(city)]
        city_orders=data.loc[data.customer_id.isin(members.customer_id)].groupby("customer_id").order_id.nunique()
        vals={}
        for group in ["control","free_delivery"]:
            ids=members.loc[members.experiment_group.eq(group),"customer_id"]
            values=ids.map(city_orders).fillna(0).to_numpy(float); vals[group]=values
        if min(len(vals["control"]),len(vals["free_delivery"]))<min_arm: continue
        t,c=vals["free_delivery"],vals["control"]; effect=float(t.mean()-c.mean()); se=float(np.sqrt(t.var(ddof=1)/len(t)+c.var(ddof=1)/len(c)))
        rows.append({"city":city,"control_users":len(c),"treatment_users":len(t),"control_orders_per_user":c.mean(),"treatment_orders_per_user":t.mean(),"absolute_effect":effect,"relative_lift":effect/c.mean() if c.mean() else np.nan,"ci95_low":effect-1.96*se,"ci95_high":effect+1.96*se,"p_value_exploratory":stats.ttest_ind(t,c,equal_var=False).pvalue,"interpretation":"exploratory subgroup; not powered for city-level claims"})
    return pd.DataFrame(rows)
