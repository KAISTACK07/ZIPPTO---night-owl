import pandas as pd
import pytest
from src.economics import attach_night_fixed_costs
from src.validation import validate_join
from src.experiment import analyze_experiment
from src.retention import customer_features, future_labels


def test_daytime_orders_never_receive_night_fixed_cost():
    orders=pd.DataFrame([{"order_id":"N","store_id":"S","created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"is_night":True,"variable_contribution":50},{"order_id":"D","store_id":"S","created_at_ist":pd.Timestamp("2026-09-28T10:00:00+05:30"),"is_night":False,"variable_contribution":50}])
    calendar=pd.DataFrame([{"store_id":"S","operating_date":pd.Timestamp("2026-09-28T00:00:00+05:30"),"orders":1,"allocated_per_order":2300}])
    result=attach_night_fixed_costs(orders,calendar).set_index("order_id")
    assert result.loc["N","fixed_store_cost_per_order"]==2300
    assert result.loc["D","fixed_store_cost_per_order"]==0


def test_join_cardinality_rejects_duplicate_dimension_key():
    with pytest.raises(ValueError,match="not unique"):
        validate_join(pd.DataFrame({"id":[1]}),pd.DataFrame({"id":[1,1]}),"id")


def test_experiment_counts_zero_order_assigned_user():
    assignments=pd.DataFrame({"customer_id":["c1","c2","c3","c4"],"experiment_group":["control","control","free_delivery","free_delivery"]})
    orders=pd.DataFrame([{"order_id":"o1","customer_id":"c1","created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"is_night":True,"gmv":100,"contribution_margin":10},{"order_id":"o2","customer_id":"c3","created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"is_night":True,"gmv":100,"contribution_margin":10}])
    result=analyze_experiment(assignments,orders,orders)
    control=next(x for x in result["groups"] if x["group"]=="control")
    assert control["assigned_users"]==2
    assert control["night_orders_per_assigned"]==0.5


def test_features_exclude_post_cutoff_orders_and_labels_are_separate():
    orders=pd.DataFrame([{"customer_id":"c1","order_id":"past","created_at_ist":pd.Timestamp("2026-09-27T23:00:00+05:30"),"gmv":20,"discount":0,"refund_gmv":0,"delivered_minutes":5,"on_time":True},{"customer_id":"c1","order_id":"future","created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"gmv":100,"discount":10,"refund_gmv":0,"delivered_minutes":8,"on_time":True}])
    customers=pd.DataFrame({"customer_id":["c1","c2"]})
    features=customer_features(orders,"2026-09-28T00:00:00+05:30",customers)
    labels=future_labels(orders,"2026-09-28T00:00:00+05:30",7,customers)
    assert features.loc[features.customer_id.eq("c1"),"spending_gmv"].iloc[0]==20
    assert features.loc[features.customer_id.eq("c2"),"order_frequency"].iloc[0]==0
    assert labels.loc[labels.customer_id.eq("c1"),"future_orders"].iloc[0]==1
