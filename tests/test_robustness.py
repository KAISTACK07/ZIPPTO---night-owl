import pandas as pd
import pytest
from src.experiment_robustness import pre_treatment_balance, novelty_sensitivity, assignment_integrity, standardized_mean_difference
from src.finance import financial_sensitivity, city_break_even


def _assignment_fixture():
    assignments=pd.DataFrame({"customer_id":["a","b","c","d"],"experiment_group":["control","control","free_delivery","free_delivery"],"assigned_at":["2026-09-28"]*4})
    customers=pd.DataFrame({"customer_id":["a","b","c","d"],"city":["X","X","Y","Y"],"signup_date":["2026-01-01","2026-02-01","2026-01-01","2026-02-01"]})
    return assignments,customers


def test_balance_keeps_zero_order_users_and_flags_smd():
    assignments,customers=_assignment_fixture()
    delivered=pd.DataFrame({"customer_id":["a","c"],"order_id":["o1","o2"],"created_at_ist":[pd.Timestamp("2026-09-01T01:00:00+05:30")]*2,"is_night":[True,True],"gmv":[100,400]})
    refunds=pd.DataFrame(columns=["customer_id","order_id","created_at_ist","gmv"])
    raw=pd.DataFrame(columns=["order_id","customer_id","status","is_test","created_at","source_system"])
    balance,features=pre_treatment_balance(customers,assignments,delivered,refunds,raw)
    assert len(features)==4
    assert features.loc[features.customer_id.eq("b"),"historical_orders"].iloc[0]==0
    assert "imbalanced_over_0_1" in balance
    assert balance.loc[balance.variable.eq("city"),"type"].eq("categorical_indicator").all()


def test_novelty_sensitivity_uses_matched_exposure_windows():
    assignments,customers=_assignment_fixture()
    rows=[]
    for day in range(28):
        rows.append({"customer_id":"c","order_id":f"o{day}","created_at_ist":pd.Timestamp("2026-09-28T00:00:00+05:30")+pd.Timedelta(days=day),"is_night":True})
    orders=pd.DataFrame(rows)
    result=novelty_sensitivity(assignments,orders,replicates=50)
    assert set(result.window)=={"3_day","7_day","14_day","equal_halves"}
    assert result.early_exposure_days.eq(result.later_exposure_days).all()
    assert result.early_minus_later_effect_per_user_day.notna().all()


def test_financial_sensitivity_has_baseline_and_no_elasticity_assumption():
    orders=pd.DataFrame({"order_id":["a","b"],"is_night":[True,True],"gmv":[100,100],"discount":[0,0],"delivery_fee":[10,10],"rider_cost":[20,20],"packaging_cost":[5,5]})
    calendar=pd.DataFrame({"fixed_cost":[100]})
    result=financial_sensitivity(orders,calendar,{"gross_margin_on_goods":.22},volume_multipliers=(1,),aov_multipliers=(1,),rider_cost_multipliers=(1,),fixed_cost_multipliers=(1,))
    assert result.contribution_margin.iloc[0]==pytest.approx(-86)
    assert "no demand elasticity" in result.scenario_type.iloc[0]


def test_balance_smd_threshold_and_assignment_integrity():
    assert abs(standardized_mean_difference([0,0,0,0],[1,1,1,1]))>0.1
    assignments,customers=_assignment_fixture()
    orders=pd.DataFrame({"customer_id":["a"],"created_at_ist":[pd.Timestamp("2026-10-01T01:00:00+05:30")]})
    integrity=assignment_integrity(assignments,customers,orders)
    assert integrity["duplicate_assignment_rows"]==0
    assert integrity["assigned_users_with_zero_post_launch_orders"]==3
