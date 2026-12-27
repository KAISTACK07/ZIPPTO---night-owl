"""Pure data helpers used by the aggregate-only Streamlit dashboard."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd


AGGREGATE_CSV_FILES = frozenset({
    "pilot_kpis.csv", "experiment_secondary.csv",
    "answers.csv", "city_break_even.csv", "city_daypart_metrics.csv", "city_profitability.csv",
    "cleaning_reconciliation.csv", "experiment_balance.csv", "experiment_city_heterogeneity.csv",
    "experiment_cuped_sensitivity.csv", "financial_sensitivity.csv", "financial_summary.csv", "night_scenario_baseline.csv",
    "hourly_performance.csv", "hourly_weekly_metrics.csv", "novelty_sensitivity.csv",
    "refund_rates.csv", "sql_pandas_reconciliation.csv", "store_night_break_even.csv",
    "store_night_costs.csv", "store_profitability.csv", "store_utilisation.csv",
    "weekly_profitability.csv", "weekly_retention_cohorts.csv", "weekly_retention_cohort_matrix.csv",
})
AGGREGATE_JSON_FILES = frozenset({
    "assignment_integrity.json", "experiment_summary.json", "fixed_cost_reconciliation.json",
})
SCENARIO_FACTORS = (
    "volume_multiplier", "aov_multiplier", "rider_cost_multiplier", "fixed_cost_multiplier",
)


def load_aggregate_csv(output_dir: Path | str, filename: str) -> pd.DataFrame:
    if filename not in AGGREGATE_CSV_FILES:
        raise ValueError(f"'{filename}' is not an approved aggregate dashboard file")
    path = Path(output_dir) / filename
    frame = pd.read_csv(path)
    return frame


def load_aggregate_json(output_dir: Path | str, filename: str) -> dict[str, Any]:
    if filename not in AGGREGATE_JSON_FILES:
        raise ValueError(f"'{filename}' is not an approved aggregate dashboard file")
    value = json.loads((Path(output_dir) / filename).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"'{filename}' must contain a JSON object")
    return value


def answer_value(answers: pd.DataFrame, question_number: int, field: str) -> float:
    rows = answers.loc[answers["question_number"].eq(question_number), "answer"]
    if len(rows) != 1:
        raise ValueError(f"Expected one answer row for question {question_number}")
    records = json.loads(rows.iloc[0])
    if not records or field not in records[0]:
        raise ValueError(f"Answer {question_number} does not contain '{field}'")
    return float(records[0][field])


def dashboard_kpis(finance: pd.DataFrame, answers: pd.DataFrame, experiment: dict[str, Any], fixed: dict[str, Any]) -> dict[str, float | int | bool]:
    indexed = finance.set_index("daypart")
    night = indexed.loc["night"]
    return {
        "delivered_orders": int(answer_value(answers, 1, "delivered_orders")),
        "night_order_share_pct_since_launch": answer_value(answers, 3, "night_order_share_pct"),
        "night_contribution": float(night["contribution_margin"]),
        "night_contribution_per_order": float(night["margin_per_order"]),
        "night_order_effect_per_assigned": float(experiment["night_orders_per_assigned_effect"]),
        "night_order_lift_pct": 100 * float(experiment["relative_lift"]),
        "variable_contribution_effect_per_assigned": float(experiment["combined_variable_contribution_per_assigned_effect"]),
        "fixed_cost_reconciled": abs(float(fixed["difference"])) < 0.01,
    }


def filter_city(frame: pd.DataFrame, city: str | None, city_column: str = "city") -> pd.DataFrame:
    result = frame.copy()
    if city and city != "All cities":
        if city_column not in result:
            return result.iloc[0:0]
        result[city_column] = result[city_column].astype(str).str.strip()
        return result.loc[result[city_column].eq(city.strip())].copy()
    return result


def filter_week_range(frame: pd.DataFrame, start_week: str | None, end_week: str | None, week_column: str = "week") -> pd.DataFrame:
    if week_column not in frame:
        return frame.iloc[0:0].copy()
    if start_week is None or end_week is None:
        return frame.copy()
    if start_week > end_week:
        raise ValueError("start_week must be less than or equal to end_week")
    return frame.loc[frame[week_column].astype(str).between(start_week, end_week)].copy()


def scenario_slice(frame: pd.DataFrame, varying_factor: str, fixed_values: dict[str, float]) -> pd.DataFrame:
    if varying_factor not in SCENARIO_FACTORS:
        raise ValueError(f"Unknown scenario factor: {varying_factor}")
    expected = set(SCENARIO_FACTORS) - {varying_factor}
    if set(fixed_values) != expected:
        raise ValueError(f"fixed_values must set exactly: {', '.join(sorted(expected))}")
    result = frame.copy()
    for factor, value in fixed_values.items():
        result = result.loc[result[factor].eq(float(value))]
    return result.sort_values(varying_factor).copy()


def csv_download_bytes(frame: pd.DataFrame) -> bytes:
    """Serialize a selected, already allowlisted aggregate frame for download."""
    return frame.to_csv(index=False).encode("utf-8-sig")
