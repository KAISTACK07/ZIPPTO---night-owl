import pandas as pd
from src.data_loader import load_inputs
from src.cleaning import clean_orders


def test_supplied_dataset_cleaning_reconciliation():
    data=load_inputs()
    delivered,refunds,audit=clean_orders(data["orders"],data["customers"],data["stores"],data["riders"])
    assert audit["raw_rows"] == 340249
    assert audit["exact_duplicate_rows"] == 1133
    assert audit["rows_after_exact_deduplication"] == 339116
    assert audit["additional_logical_duplicate_rows"] == 2569
    assert audit["total_duplicate_rows_removed"] == 3702
    assert audit["test_events"] == 900
    assert audit["cancelled_events"] == 8661
    assert audit["refund_events"] == 10005
    assert len(delivered) == 316981
    assert abs(-refunds.gmv.sum() - 3374553.45) < 0.01
    assert refunds.parent_order_found.all()
