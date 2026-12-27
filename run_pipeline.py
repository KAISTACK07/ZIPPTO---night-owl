import json
import pandas as pd
import sqlite3
from src.config import ROOT, load_costs
from src.data_loader import load_inputs
from src.cleaning import clean_orders
from src.economics import order_economics, allocate_night_costs, attach_night_fixed_costs
from src.database import write_database
from src.experiment import analyze_experiment
from src.metrics import summarize_orders
from src.answer_generation import generate_answers
from src.finance import financial_summary, customer_refund_rates, break_even_by_store_night, city_profitability, store_profitability, fixed_cost_reconciliation, hourly_performance, weekly_performance
from src.parity import validate_sql_pandas
from src.retention import customer_features, future_labels, weekly_retention, weekly_retention_matrix, customer_analytics
from src.experiment_robustness import pre_treatment_balance, save_love_plot, novelty_sensitivity, save_novelty_plot, assignment_integrity, cuped_sensitivity, city_experiment_heterogeneity
from src.finance import city_break_even, financial_sensitivity
from src.recommendation import append_business_recommendation
from src.scenario import scenario_baselines
from src.pilot_metrics import kpi_slices, secondary_outcomes


def main():
    data=load_inputs()
    orders,refunds,audit=clean_orders(data["orders"],data["customers"],data["stores"],data["riders"])
    costs=load_costs()
    econ=order_economics(orders,costs,data["cost_rider_by_hour"])
    econ["on_time"]=econ.delivered_minutes.le(econ.promised_minutes)
    econ["refund_gmv"]=econ.order_id.map(refunds.assign(parent_order_id=refunds.order_id.str.removesuffix("-R")).groupby("parent_order_id").gmv.sum()).fillna(0)
    calendar_end=econ.created_at_ist.max().normalize()
    calendar=allocate_night_costs(econ,data["stores"],costs,end=calendar_end)
    econ=attach_night_fixed_costs(econ,calendar)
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
    parity=validate_sql_pandas(db,ROOT/"sql"/"answers.sql",out/"answers.csv",data["orders"],econ,refunds,data["experiment_assignment"],data["stores"],calendar,out/"sql_pandas_reconciliation.csv")
    (out/"cleaning_audit.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
    experiment=analyze_experiment(data["experiment_assignment"],econ,econ,refunds)
    kpi_slices(econ,data["experiment_assignment"]).to_csv(out/"pilot_kpis.csv",index=False)
    secondary_outcomes(econ,data["experiment_assignment"]).to_csv(out/"experiment_secondary.csv",index=False)
    (out/"experiment_summary.json").write_text(json.dumps(experiment,indent=2),encoding="utf-8")
    balance,balance_features=pre_treatment_balance(data["customers"],data["experiment_assignment"],econ,refunds,data["orders"])
    balance.to_csv(out/"experiment_balance.csv",index=False)
    save_love_plot(balance,out/"experiment_balance_love_plot.png")
    novelty=novelty_sensitivity(data["experiment_assignment"],econ)
    novelty.to_csv(out/"novelty_sensitivity.csv",index=False)
    save_novelty_plot(novelty,out/"novelty_sensitivity.png")
    (out/"assignment_integrity.json").write_text(json.dumps(assignment_integrity(data["experiment_assignment"],data["customers"],econ),indent=2),encoding="utf-8")
    cuped_sensitivity(data["experiment_assignment"],econ,balance_features).to_csv(out/"experiment_cuped_sensitivity.csv",index=False)
    city_experiment_heterogeneity(data["experiment_assignment"],econ,data["customers"]).to_csv(out/"experiment_city_heterogeneity.csv",index=False)
    summarize_orders(econ,["city","is_night"]).to_csv(out/"city_daypart_metrics.csv",index=False)
    summary,utilisation=financial_summary(econ,calendar,data["stores"])
    summary.to_csv(out/"financial_summary.csv",index=False)
    utilisation.to_csv(out/"store_utilisation.csv",index=False)
    city_profitability(econ,calendar,data["stores"]).to_csv(out/"city_profitability.csv",index=False)
    store_profitability(econ,calendar,data["stores"]).to_csv(out/"store_profitability.csv",index=False)
    (out/"fixed_cost_reconciliation.json").write_text(json.dumps(fixed_cost_reconciliation(econ,calendar),indent=2),encoding="utf-8")
    hourly_performance(econ).to_csv(out/"hourly_performance.csv",index=False)
    weekly_performance(econ,calendar).to_csv(out/"weekly_profitability.csv",index=False)
    customer_refund_rates(econ).to_csv(out/"refund_rates.csv",index=False)
    break_even_by_store_night(econ,calendar).to_csv(out/"store_night_break_even.csv",index=False)
    city_gap=city_break_even(econ,calendar,data["stores"])
    city_gap.to_csv(out/"city_break_even.csv",index=False)
    scenario_baselines(econ, city_gap).to_csv(out/"night_scenario_baseline.csv", index=False)
    financial_sensitivity(econ,calendar,costs).to_csv(out/"financial_sensitivity.csv",index=False)
    feature_cutoff=econ.created_at_ist.max().normalize()+pd.Timedelta(days=1)-pd.Timedelta(days=28)
    customer_features(econ,feature_cutoff,data["customers"]).to_csv(out/"customer_features.csv",index=False)
    future_labels(econ,feature_cutoff,28,data["customers"]).to_csv(out/"customer_future_labels.csv",index=False)
    customer_analytics(econ,data["customers"],feature_cutoff).to_csv(out/"customer_analytics.csv",index=False)
    weekly_retention(econ).to_csv(out/"weekly_retention_cohorts.csv",index=False)
    weekly_retention_matrix(econ).to_csv(out/"weekly_retention_cohort_matrix.csv")
    append_business_recommendation(ROOT/"reports"/"business_answers.md",summary,experiment,city_gap,pd.read_csv(out/"store_night_break_even.csv"),balance,pd.read_csv(out/"financial_sensitivity.csv"))
    econ.assign(hour=econ.local_hour,week=econ.created_at_ist.dt.strftime("%G-W%V")).groupby(["hour","week"],as_index=False).agg(orders=("order_id","count"),gmv=("gmv","sum"),contribution=("contribution_margin","sum")).to_csv(out/"hourly_weekly_metrics.csv",index=False)
    print(f"Pipeline complete: {len(econ):,} delivered orders; {len(refunds):,} refund events; outputs in {out}")

if __name__ == "__main__": main()
