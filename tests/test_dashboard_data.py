import json

import pandas as pd
import pytest

from src.dashboard_data import (
    answer_value,
    csv_download_bytes,
    dashboard_kpis,
    filter_city,
    filter_week_range,
    load_aggregate_csv,
    load_aggregate_json,
    scenario_slice,
)


def test_dashboard_kpis_use_validated_since_launch_answer(tmp_path):
    finance = pd.DataFrame([
        {"daypart": "day", "orders": 287638, "contribution_margin": 27994420.0, "margin_per_order": 97.325},
        {"daypart": "night", "orders": 29343, "contribution_margin": -631513.43, "margin_per_order": -21.5218},
    ])
    answers = pd.DataFrame([
        {"question_number": 1, "answer": '[{"delivered_orders":316981}]'},
        {"question_number": 3, "answer": '[{"night_order_share_pct":16.8903906151}]'},
    ])
    experiment = {
        "night_orders_per_assigned_effect": 0.0965767,
        "relative_lift": 0.14855,
        "combined_variable_contribution_per_assigned_effect": -7.465,
    }
    fixed = {"difference": 0.0}

    kpis = dashboard_kpis(finance, answers, experiment, fixed)

    assert kpis["delivered_orders"] == 316981
    assert kpis["night_order_share_pct_since_launch"] == pytest.approx(16.8903906151)
    assert kpis["night_contribution"] == pytest.approx(-631513.43)
    assert kpis["night_contribution_per_order"] == pytest.approx(-21.5218)
    assert kpis["night_order_effect_per_assigned"] == pytest.approx(0.0965767)
    assert kpis["night_order_lift_pct"] == pytest.approx(14.855)
    assert kpis["fixed_cost_reconciled"] is True


def test_answer_value_rejects_missing_or_ambiguous_question():
    frame = pd.DataFrame([
        {"question_number": 1, "answer": '[{"delivered_orders":316981}]'},
        {"question_number": 1, "answer": '[{"delivered_orders":316981}]'},
    ])
    with pytest.raises(ValueError, match="Expected one answer row"):
        answer_value(frame, 1, "delivered_orders")


def test_city_filter_trims_canonical_city_names_and_returns_empty_for_unknown():
    frame = pd.DataFrame({"city": [" Bengaluru", "Mumbai ", "Bengaluru"]})
    selected = filter_city(frame, "Bengaluru")
    assert selected["city"].tolist() == ["Bengaluru", "Bengaluru"]
    assert filter_city(frame, "No Such City").empty
    assert len(filter_city(frame, "All cities")) == 3


def test_week_range_includes_both_bounds_and_validates_order():
    frame = pd.DataFrame({"week": ["2026-W40", "2026-W41", "2026-W42"], "orders": [1, 2, 3]})
    assert filter_week_range(frame, "2026-W40", "2026-W41")["orders"].tolist() == [1, 2]
    assert filter_week_range(frame, "2026-W44", "2026-W45").empty
    with pytest.raises(ValueError, match="start_week"):
        filter_week_range(frame, "2026-W42", "2026-W40")


def test_aggregate_download_allowlist_blocks_customer_grain_and_sqlite(tmp_path):
    (tmp_path / "financial_summary.csv").write_text("daypart,orders\nnight,29343\n", encoding="utf-8")
    (tmp_path / "experiment_summary.json").write_text('{"groups": []}', encoding="utf-8")
    assert len(load_aggregate_csv(tmp_path, "financial_summary.csv")) == 1
    assert load_aggregate_json(tmp_path, "experiment_summary.json") == {"groups": []}
    for unsafe in ("cleaned_orders.csv", "customer_features.csv", "customer_analytics.csv", "customer_future_labels.csv", "zippto.sqlite", "../customers.csv"):
        with pytest.raises(ValueError, match="approved aggregate"):
            load_aggregate_csv(tmp_path, unsafe)
    with pytest.raises(ValueError, match="approved aggregate"):
        load_aggregate_json(tmp_path, "customer_features.json")


def test_csv_download_is_utf8_and_omits_dataframe_index():
    payload = csv_download_bytes(pd.DataFrame({"city": ["Bengaluru"], "margin": [-10.5]}))
    decoded = payload.decode("utf-8-sig")
    assert decoded.startswith("city,margin")
    assert "0," not in decoded


def test_scenario_slice_holds_three_inputs_fixed_and_varies_the_fourth():
    frame = pd.DataFrame({
        "volume_multiplier": [0.75, 1.0, 1.25, 0.75],
        "aov_multiplier": [1.0, 1.0, 1.0, 0.8],
        "rider_cost_multiplier": [1.0, 1.0, 1.0, 1.0],
        "fixed_cost_multiplier": [1.0, 1.0, 1.0, 1.0],
        "contribution_margin": [-10, 0, 10, -20],
    })
    selected = scenario_slice(frame, "volume_multiplier", {
        "aov_multiplier": 1.0,
        "rider_cost_multiplier": 1.0,
        "fixed_cost_multiplier": 1.0,
    })
    assert selected["volume_multiplier"].tolist() == [0.75, 1.0, 1.25]
    assert selected["contribution_margin"].tolist() == [-10, 0, 10]
    with pytest.raises(ValueError, match="fixed_values"):
        scenario_slice(frame, "volume_multiplier", {"aov_multiplier": 1.0})
