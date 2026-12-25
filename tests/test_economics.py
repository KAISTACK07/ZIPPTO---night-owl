import pandas as pd
import pytest
from src.economics import order_economics, allocate_night_costs
from src.finance import break_even_by_store_night


def test_fixed_cost_calendar_includes_zero_order_nights():
    stores=pd.DataFrame([{"store_id":"S1","city":"X","night_enabled":True},{"store_id":"S2","city":"X","night_enabled":True}])
    orders=pd.DataFrame([{"store_id":"S1","is_night":True,"created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30")}])
    calendar=allocate_night_costs(orders,stores,{"night_store_cost_per_store_per_night_inr":2300},end="2026-09-28")
    assert len(calendar)==2
    assert calendar.orders.tolist()==[1,0]
    assert calendar.fixed_cost.sum()==4600
    assert calendar.allocated_per_order.iloc[0]==2300
    assert pd.isna(calendar.allocated_per_order.iloc[1])


def test_financial_formula_uses_local_rider_hour():
    orders=pd.DataFrame([{"created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"gmv":100,"discount":10,"delivery_fee":15}])
    result=order_economics(orders,{"gross_margin_on_goods":0.22,"packaging_cost_per_order":7},pd.DataFrame({"hour":[1],"rider_cost_per_order":[58]}))
    assert result.net_revenue.iloc[0]==34.8
    assert result.variable_contribution.iloc[0]==pytest.approx(-30.2)


def test_nonpositive_variable_contribution_has_no_finite_break_even():
    orders=pd.DataFrame([{"store_id":"S","order_id":"o","is_night":True,"created_at_ist":pd.Timestamp("2026-09-28T01:00:00+05:30"),"variable_contribution":-2}])
    calendar=pd.DataFrame([{"store_id":"S","operating_date":pd.Timestamp("2026-09-28T00:00:00+05:30"),"orders":1,"fixed_cost":2300}])
    result=break_even_by_store_night(orders,calendar)
    assert pd.isna(result.break_even_orders.iloc[0])
    assert not bool(result.break_even_achieved.iloc[0])
