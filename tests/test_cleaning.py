import pandas as pd
import pytest
from src.cleaning import clean_orders, normalize_timestamp, is_night


def event(order_id, city="Bengaluru", created="2026-09-28 00:00:00", source="app", status="DELIVERED", gmv=100.0, test=False):
    return {"order_id":order_id,"customer_id":"C1","store_id":"S1","rider_id":"R1","city":city,"created_at":created,"source_system":source,"status":status,"gmv":gmv,"discount":0.0,"delivery_fee":15.0,"promo_code":"","promised_minutes":10,"delivered_minutes":8.0,"is_test":test}


def dimensions():
    return (pd.DataFrame([{"customer_id":"C1"}]),pd.DataFrame([{"store_id":"S1","city":"Bengaluru"}]),pd.DataFrame([{"rider_id":"R1"}]))


def test_utc_conversion_and_night_boundaries():
    assert normalize_timestamp("2026-09-27T18:30:00Z","app").hour == 0
    assert is_night(pd.Timestamp("2026-09-28 00:00",tz="Asia/Kolkata"))
    assert not is_night(pd.Timestamp("2026-09-28 04:00",tz="Asia/Kolkata"))


def test_canonical_logical_dedup_refunds_and_reconciliation():
    rows=[event("O1"),event("O1",city="bengaluru ",created="2026-09-27T18:30:00Z",source="legacy_pos"),event("O1-R",status="REFUNDED",gmv=-20),event("O1-R",city="Bangalore",created="2026-09-27T18:30:00Z",source="legacy_pos",status="REFUNDED",gmv=-20),event("O2",test=True)]
    customers,stores,riders=dimensions()
    delivered,refunds,audit=clean_orders(pd.DataFrame(rows),customers,stores,riders)
    assert len(delivered)==1
    assert len(refunds)==1
    assert delivered.iloc[0].refund_gmv == -20
    assert audit["exact_duplicate_rows"] == 0
    assert audit["additional_logical_duplicate_rows"] == 2
    assert audit["test_events"] == 1
    assert audit["reconciliation"][-1]["rows"] == 1


def test_conflicting_duplicate_transaction_fails():
    rows=[event("O1",gmv=100),event("O1",city="Bangalore",gmv=101)]
    customers,stores,riders=dimensions()
    with pytest.raises(ValueError,match="Conflicting transactions"):
        clean_orders(pd.DataFrame(rows),customers,stores,riders)
