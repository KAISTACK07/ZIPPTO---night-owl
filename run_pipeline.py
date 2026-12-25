import json
import pandas as pd
import sqlite3
from src.config import ROOT, load_costs
from src.data_loader import load_inputs
from src.cleaning import clean_orders
from src.economics import order_economics, allocate_night_costs
from src.database import write_database
from src.experiment import analyze_experiment
from src.metrics import summarize_orders
from src.answer_generation import generate_answers
from src.finance import financial_summary, customer_refund_rates


def main():
    data=load_inputs()
    orders,refunds,audit=clean_orders(data["orders"],data["customers"],data["stores"],data["riders"])
    costs=load_costs()
    econ=order_economics(orders,costs,data["cost_rider_by_hour"])
    econ["on_time"]=econ.delivered_minutes.le(econ.promised_minutes)
    econ["refund_gmv"]=econ.order_id.map(refunds.assign(parent_order_id=refunds.order_id.str.removesuffix("-R")).groupby("parent_order_id").gmv.sum()).fillna(0)
    calendar_end=econ.created_at_ist.max().normalize()
    calendar=allocate_night_costs(econ,data["stores"],costs,end=calendar_end)
    night_cost=calendar.loc[calendar.orders.gt(0),["store_id","operating_date","allocated_per_order"]]
    econ["operating_date"]=econ.created_at_ist.dt.normalize()
    econ=econ.merge(night_cost,on=["store_id","operating_date"],how="left",validate="many_to_one")
    econ["fixed_store_cost_per_order"]=econ.allocated_per_order.where(econ.is_night,0).fillna(0)
    econ["contribution_margin"]=econ.variable_contribution-econ.fixed_store_cost_per_order
    out=ROOT/"outputs"; out.mkdir(exist_ok=True)
    audit_path=out/"cleaning_audit.json"; audit_path.write_text(json.dumps(audit,indent=2),encoding="utf-8")
    pd.DataFrame(audit["reconciliation"]).to_csv(out/"cleaning_reconciliation.csv",index=False)
    econ.to_csv(out/"cleaned_orders.csv",index=False)
    calendar.to_csv(out/"store_night_costs.csv",index=False)
    db=out/"zippto.sqlite"
    audit_frame=pd.DataFrame({"issue":["cleaning_reconciliation"],"value":[json.dumps(audit)]})
    write_database({"orders":econ,"refunds":refunds,"customers":data["customers"],"stores":data["stores"],"experiment_assignment":data["experiment_assignment"],"store_night_costs":calendar,"raw_orders":data["orders"],"cleaning_audit":audit_frame},db)
    refund_totals=refunds.groupby("parent_order_id",as_index=False).gmv.sum().rename(columns={"gmv":"refund_gmv"})
    with sqlite3.connect(db) as connection:
        refund_totals.to_sql("refunds_by_parent",connection,if_exists="replace",index=False)
        connection.executescript("CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id); CREATE INDEX IF NOT EXISTS idx_orders_order ON orders(order_id); CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at_ist); CREATE INDEX IF NOT EXISTS idx_refund_parent ON refunds_by_parent(parent_order_id); CREATE INDEX IF NOT EXISTS idx_store_nights_key ON store_night_costs(store_id, operating_date);")
        connection.executescript((ROOT/"sql"/"views.sql").read_text(encoding="utf-8"))
    generate_answers(db,ROOT/"sql"/"answers.sql",ROOT/"data"/"questions.md",out/"answers.csv",ROOT/"reports"/"business_answers.md")
    (out/"cleaning_audit.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
    experiment=analyze_experiment(data["experiment_assignment"],econ,econ,refunds)
    (out/"experiment_summary.json").write_text(json.dumps(experiment,indent=2),encoding="utf-8")
    summarize_orders(econ,["city","is_night"]).to_csv(out/"city_daypart_metrics.csv",index=False)
    summary,utilisation=financial_summary(econ,calendar,data["stores"])
    summary.to_csv(out/"financial_summary.csv",index=False)
    utilisation.to_csv(out/"store_utilisation.csv",index=False)
    econ.groupby(["city","is_night"],as_index=False).agg(orders=("order_id","nunique"),net_revenue=("net_revenue","sum"),variable_contribution=("variable_contribution","sum"),contribution_margin=("contribution_margin","sum"),refund_gmv=("refund_gmv","sum")).to_csv(out/"city_profitability.csv",index=False)
    econ.groupby(["store_id","city","is_night"],as_index=False).agg(orders=("order_id","nunique"),gmv=("gmv","sum"),contribution_margin=("contribution_margin","sum")).to_csv(out/"store_profitability.csv",index=False)
    customer_refund_rates(econ).to_csv(out/"refund_rates.csv",index=False)
    econ.assign(hour=econ.local_hour,week=econ.created_at_ist.dt.to_period("W-SUN").astype(str)).groupby(["hour","week"],as_index=False).agg(orders=("order_id","count"),gmv=("gmv","sum"),contribution=("contribution_margin","sum")).to_csv(out/"hourly_weekly_metrics.csv",index=False)
    print(f"Pipeline complete: {len(econ):,} delivered orders; {len(refunds):,} refund events; outputs in {out}")

if __name__ == "__main__": main()
