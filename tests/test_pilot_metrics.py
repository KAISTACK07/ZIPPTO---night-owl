import pandas as pd
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_published_pilot_totals():
    data = pd.read_csv(ROOT / "outputs/pilot_kpis.csv")
    keys = ["city", "store_id", "week", "band", "arm"]
    assert not data.duplicated(keys).any()
    assert data.purchasers.min() >= 20
    assert (data.repeaters <= data.purchasers).all()
    for band, count, margin in [("Night", 29343, -21.5218), ("Day", 144383, 97.1743)]:
        row = data.loc[data.city.eq("All") & data.store_id.eq("All") &
                       data.week.eq("All") & data.arm.eq("All") & data.band.eq(band)].iloc[0]
        assert row.orders == count
        assert row.margin / row.orders == pytest.approx(margin, abs=0.001)
        if band == "Night":
            assert row.repeaters / row.purchasers == pytest.approx(.857159, abs=1e-6)


def test_secondary_experiment_intervals():
    data = pd.read_csv(ROOT / "outputs/experiment_secondary.csv")
    assert len(data) == 4
    assert ((data.low < data.difference) & (data.difference < data.high)).all()
    night = data[data.scope.eq("Night")].set_index("metric")
    assert night.loc["Conversion", "p_value"] == pytest.approx(.377273, abs=1e-6)
    assert night.loc["AOV", "p_value"] == pytest.approx(.708119, abs=1e-6)
