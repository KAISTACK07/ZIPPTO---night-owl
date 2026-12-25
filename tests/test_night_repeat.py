import pandas as pd
import pytest

pytest.importorskip("sklearn")
from src.night_repeat import FEATURES, WINDOW, snapshot, evaluate
from src.config import LAUNCH_AT, ROOT


def test_night_cutoff_and_eligibility():
    t = pd.Timestamp(LAUNCH_AT) + WINDOW
    rows = [("a",t-WINDOW,True), ("a",t,True), ("b",t-WINDOW,True),
            ("b",t+WINDOW,True), ("c",t,True), ("d",t-pd.Timedelta(hours=12),False),
            ("a",t-pd.Timedelta(minutes=1),False)]
    orders = pd.DataFrame(rows, columns=["customer_id","created_at_ist","is_night"])
    orders["order_id"] = range(len(rows))
    orders["delivered_minutes"] = 15
    orders["gmv"] = 100
    x,y = snapshot(orders,t)
    assert y.to_dict() == {"a":1,"b":0}
    assert x.loc["a"].to_dict() == dict(night_orders=1,night_recency_days=14,night_aov=100,day_orders=0)
    orders.loc[orders.created_at_ist >= t,"gmv"] = 999
    pd.testing.assert_frame_equal(x,snapshot(orders,t)[0])


def test_incomplete_window_fails():
    with pytest.raises(ValueError,match="Incomplete"):
        evaluate(pd.DataFrame({"created_at_ist":[pd.Timestamp(LAUNCH_AT)]}))


def test_temporal_evaluation_and_private_outputs():
    path = ROOT/"outputs"/"cleaned_orders.csv"
    if not path.exists():
        pytest.skip("Requires local pipeline outputs")
    data = pd.read_csv(path, usecols=["customer_id","created_at_ist","order_id","is_night","gmv","delivered_minutes","city"])
    data["created_at_ist"] = pd.to_datetime(data.created_at_ist, utc=True).dt.tz_convert("Asia/Kolkata")
    metrics, importance, calibration, ci, groups, drift = evaluate(data, include_audit=True)
    test = metrics.loc[metrics.split.eq("test")]
    assert set(test.model) == {"prior_rate","frequency","full"}
    assert test.eligible.tolist() == [5026]*3
    assert test.returning.tolist() == [2657]*3
    assert set(importance.feature) == set(FEATURES)
    assert calibration.customers.sum() == 5026
    assert ci[0] < ci[1]
    for name, generated in [("group_audit", groups), ("feature_shift", drift)]:
        published = pd.read_csv(ROOT/"reports"/"night_repeat"/f"{name}.csv")
        pd.testing.assert_frame_equal(generated, published, rtol=1e-6, atol=1e-8)
    for report in (metrics,importance,calibration,groups,drift):
        assert "customer_id" not in report
