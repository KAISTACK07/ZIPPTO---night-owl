from pathlib import Path
import math

import pandas as pd
import pytest

from src.scenario import ScenarioBaseline, ScenarioInputs, baseline_for_city, calculate, single_lever_thresholds

OUT = Path(__file__).resolve().parents[1] / "outputs"


@pytest.fixture
def cities():
    return pd.read_csv(OUT / "night_scenario_baseline.csv")


def test_network_and_city_baselines_reconcile(cities):
    result = calculate(baseline_for_city(cities))
    finance = pd.read_csv(OUT / "financial_summary.csv").set_index("daypart").loc["night"]
    refunds = pd.read_csv(OUT / "refund_rates.csv").loc[lambda f: f.is_night].iloc[0]
    for metric in ["orders", "gross_gmv", "net_revenue", "rider_cost", "packaging_cost", "variable_contribution", "contribution_margin"]:
        assert result[metric] == pytest.approx(finance[metric], abs=1e-6)
    assert result["fixed_cost"] == pytest.approx(finance.fixed_store_cost)
    assert result["net_gmv"] == pytest.approx(finance.gross_gmv + refunds.refund_gmv)
    city_gap = pd.read_csv(OUT / "city_break_even.csv").set_index("city")
    for city in cities.city:
        scenario = calculate(baseline_for_city(cities, city))
        assert scenario["orders"] == city_gap.loc[city, "actual_night_orders"]
        assert scenario["break_even_orders"] == city_gap.loc[city, "break_even_orders"]
        assert scenario["contribution_per_order"] == pytest.approx(city_gap.loc[city, "night_contribution_margin_per_order"])


def test_all_saved_grid_scenarios_reconcile(cities):
    baseline = baseline_for_city(cities)
    grid = pd.read_csv(OUT / "financial_sensitivity.csv")
    assert len(grid) == 108
    for row in grid.itertuples():
        actual = calculate(baseline, ScenarioInputs(row.volume_multiplier, row.aov_multiplier, row.rider_cost_multiplier, row.fixed_cost_multiplier))
        for field in ("variable_contribution", "fixed_cost", "contribution_margin"):
            assert actual[field] == pytest.approx(getattr(row, field), abs=1e-6)
        assert actual["orders"] == pytest.approx(row.scenario_night_orders)
        assert actual["required_volume_multiplier"] == pytest.approx(row.required_volume_multiplier_for_break_even)


def test_zero_volume_preserves_fixed_and_unit_economics(cities):
    base = baseline_for_city(cities)
    scenario = calculate(base, ScenarioInputs(volume=0))
    assert scenario["orders"] == 0
    assert scenario["net_gmv"] == 0
    assert scenario["contribution_margin"] == -base.fixed_cost
    assert scenario["contribution_per_order"] is None
    assert scenario["break_even_orders"] > 0
    assert single_lever_thresholds(base, ScenarioInputs(volume=0))["volume_increase_pct"] is None


def test_negative_unit_contribution_and_zero_baseline():
    base = ScenarioBaseline(10, 100, 0, 0, 22, 0, 100, 10, 20)
    assert calculate(base)["break_even_orders"] is None
    assert single_lever_thresholds(base, ScenarioInputs())["fixed_reduction_pct"] is None
    empty = ScenarioBaseline(0, 0, 0, 0, 0, 0, 0, 0, 20)
    assert calculate(empty)["break_even_orders"] is None
    assert calculate(empty)["contribution_margin"] == -20
    neutral = ScenarioBaseline(10, 100, 0, 0, 22, 0, 12, 10, 0)
    assert calculate(neutral)["break_even_orders"] == 0


@pytest.mark.parametrize("kwargs", [{"volume": -1}, {"aov": math.nan}, {"fixed": math.inf}])
def test_invalid_scenario_inputs(kwargs):
    with pytest.raises(ValueError):
        ScenarioInputs(**kwargs)


def test_thresholds_reach_break_even(cities):
    base = baseline_for_city(cities)
    thresholds = single_lever_thresholds(base, ScenarioInputs())
    for field, value in thresholds.items():
        assert value is not None
        factor = 1 + value / 100 if "increase" in field else 1 - value / 100
        inputs = ScenarioInputs(**{field.split("_")[0]: factor})
        assert calculate(base, inputs)["contribution_margin"] == pytest.approx(0, abs=1e-6)
