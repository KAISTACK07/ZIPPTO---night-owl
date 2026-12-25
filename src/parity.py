import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

LAUNCH = pd.Timestamp("2026-09-28T00:00:00+05:30")


def _records(value):
    return json.loads(value) if isinstance(value, str) else value


def pandas_answers(raw, orders, refunds, assignments, stores, calendar):
    since=orders.loc[orders.created_at_ist.ge(LAUNCH)].copy()
    parent_refunds=refunds.groupby("parent_order_id").gmv.sum()
    since["refund_gmv"]=since.order_key.map(parent_refunds).fillna(0.0)
    by_city=(since.groupby("city").apply(lambda g: (g.gmv+g.refund_gmv).sum(),include_groups=False).sort_values(ascending=False))
    daypart=since.groupby(since.is_night.map({True:"night",False:"day"}))
    aov=daypart.gmv.mean()
    ontime=daypart.on_time.mean()*100
    zero_cost=float(calendar.loc[calendar.orders.eq(0),"fixed_cost"].sum())
    cm=daypart.contribution_margin.sum()
    counts=daypart.order_id.nunique()
    cm_order={key:(float(cm[key])-(zero_cost if key=="night" else 0))/int(counts[key]) for key in counts.index}
    city_night=since[since.is_night].groupby("city").agg(cm=("contribution_margin","sum"),orders=("order_id","nunique"))
    zero_by_city=calendar.loc[calendar.orders.eq(0)].merge(stores[["store_id","city"]],on="store_id").groupby("city").fixed_cost.sum()
    city_night["cm_per_order"]=(city_night.cm-city_night.index.to_series().map(zero_by_city).fillna(0))/city_night.orders
    night_counts=since[since.is_night].groupby("customer_id").order_id.nunique()
    refund_rates=daypart.refund_gmv.sum().mul(-100).div(daypart.gmv.sum())
    assigned=assignments[["customer_id","experiment_group"]].drop_duplicates("customer_id")
    experiment=since.merge(assigned,on="customer_id",how="right",validate="many_to_one")
    experiment["night_flag"]=experiment.is_night.fillna(False).astype(int)
    exp_group=experiment.groupby("experiment_group").night_flag.sum().div(assigned.groupby("experiment_group").size())
    utc=int((raw.created_at.astype(str).str.endswith("Z")|raw.source_system.str.casefold().eq("legacy_pos")).sum())
    return {
        1:[{"delivered_orders":int(len(orders))}],
        2:[{"city":k,"net_gmv":float(v)} for k,v in by_city.items()],
        3:[{"night_order_share_pct":float(since.is_night.mean()*100)}],
        4:[{"daypart":k,"average_order_value":float(v)} for k,v in aov.sort_index().items()],
        5:[{"daypart":k,"on_time_pct":float(v)} for k,v in ontime.sort_index().items()],
        6:[{"daypart":k,"contribution_per_order":cm_order[k]} for k in sorted(cm_order)],
        7:[{"city":city_night.cm_per_order.idxmin(),"cm_per_night_order":float(city_night.cm_per_order.min())}],
        8:[{"repeat_rate_pct":float(night_counts.ge(2).mean()*100)}],
        9:[{"daypart":k,"refund_rate_pct":float(v)} for k,v in refund_rates.sort_index().items()],
        10:[{"duplicate_rows_removed":int(len(raw)-raw.order_id.astype(str).str.strip().str.upper().nunique())}],
        11:[{"utc_timestamp_rows":utc}],
        12:[{"experiment_group":group,"night_orders_per_assigned":float(rate),"total_night_orders":int(rate*int(assigned.experiment_group.eq(group).sum())),"assigned_users":int(assigned.experiment_group.eq(group).sum()),"relative_lift":float(exp_group.get("free_delivery",0)/exp_group.get("control",1)-1)} for group,rate in exp_group.sort_index().items()],
    }


def validate_sql_pandas(database_path, sql_path, answers_path, raw, orders, refunds, assignments, stores, calendar, output_path):
    sql_df=pd.read_csv(answers_path)
    expected=pandas_answers(raw,orders,refunds,assignments,stores,calendar)
    tolerances={1:0,2:0.01,3:1e-8,4:1e-8,5:1e-8,6:1e-8,7:1e-8,8:1e-8,9:1e-8,10:0,11:0,12:1e-8}
    rows=[]
    for item in sql_df.to_dict("records"):
        q=int(item["question_number"]); sql_result=_records(item["answer"]); pandas_result=expected[q]
        sql_norm=sorted(sql_result,key=lambda x: str(x.get("city",x.get("daypart",x.get("experiment_group","")))))
        pandas_norm=sorted(pandas_result,key=lambda x: str(x.get("city",x.get("daypart",x.get("experiment_group","")))))
        ok=len(sql_norm)==len(pandas_norm)
        differences=[]
        for left,right in zip(sql_norm,pandas_norm):
            if set(left)!=set(right): ok=False; break
            for key in left:
                if isinstance(left[key],(int,float)) and isinstance(right[key],(int,float)):
                    diff=abs(float(left[key])-float(right[key])); differences.append(diff)
                    if diff>tolerances[q]: ok=False
                elif left[key]!=right[key]: ok=False
        rows.append({"question_id":q,"sql_result":json.dumps(sql_norm),"pandas_result":json.dumps(pandas_norm),"difference":max(differences,default=0.0) if ok else (max(differences,default=float("inf"))),"tolerance":tolerances[q],"validation_status":"PASS" if ok else "FAIL"})
    result=pd.DataFrame(rows)
    Path(output_path).parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(output_path,index=False)
    if not result.validation_status.eq("PASS").all():
        failed=result.loc[result.validation_status.ne("PASS"),"question_id"].tolist()
        raise AssertionError(f"SQL/Pandas parity failed for questions {failed}")
    return result
