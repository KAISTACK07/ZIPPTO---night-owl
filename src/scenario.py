"""Aggregate-only, independent-input operating economics scenarios."""
from dataclasses import dataclass, fields
import math

import pandas as pd


@dataclass(frozen=True)
class ScenarioBaseline:
    orders: float
    gross_gmv: float
    discounts: float
    refund_gmv: float  # signed, negative for refunds
    goods_revenue: float
    delivery_fees: float
    rider_cost: float
    packaging_cost: float
    fixed_cost: float

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if not math.isfinite(value) or (field.name != "refund_gmv" and value < 0):
                raise ValueError(f"Invalid baseline {field.name}: {value}")
        if self.refund_gmv > 0:
            raise ValueError("Refund GMV must be signed and non-positive")
        if not self.orders and any(getattr(self, f.name) for f in fields(self)
                                   if f.name not in {"orders", "fixed_cost"}):
            raise ValueError("Zero-order baseline cannot have order-driven totals")


@dataclass(frozen=True)
class ScenarioInputs:
    volume: float = 1.0
    aov: float = 1.0
    rider: float = 1.0
    fixed: float = 1.0

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"Invalid scenario multiplier: {field.name}")


def baseline_for_city(frame: pd.DataFrame, city: str = "All cities") -> ScenarioBaseline:
    """Sum component totals before computing any per-order values."""
    selected = frame if city == "All cities" else frame.loc[frame.city.eq(city)]
    if selected.empty:
        raise ValueError(f"No scenario baseline for {city}")
    if selected.city.duplicated().any():
        raise ValueError("Duplicate city scenario baseline")
    names = [f.name for f in fields(ScenarioBaseline)]
    values = selected[names].apply(pd.to_numeric, errors="raise")
    if values.isna().any().any():
        raise ValueError("Missing scenario baseline components")
    # Check each city individually before pooling.
    for record in values.to_dict("records"):
        ScenarioBaseline(**record)
    return ScenarioBaseline(**values.sum().to_dict())


def scenario_baselines(orders, city_gap):
    """Build safe, city-grain night components from the validated pipeline."""
    night = orders.loc[orders.is_night]
    amounts = night.groupby("city").agg(
        orders=("order_id", "nunique"), gross_gmv=("gmv", "sum"),
        discounts=("discount", "sum"), refund_gmv=("refund_gmv", "sum"),
        net_revenue=("net_revenue", "sum"), delivery_fees=("delivery_fee", "sum"),
        rider_cost=("rider_cost", "sum"), packaging_cost=("packaging_cost", "sum"),
    ).reset_index()
    amounts["goods_revenue"] = amounts.pop("net_revenue") - amounts.delivery_fees
    frame = city_gap[["city", "fixed_cost"]].merge(amounts, on="city", how="outer", validate="one_to_one").fillna(0)
    return frame[["city"] + [f.name for f in fields(ScenarioBaseline)]]


def calculate(b: ScenarioBaseline, inputs: ScenarioInputs = ScenarioInputs()) -> dict:
    """Expected volume can be fractional; required order counts round up.

    AOV scales gross GMV, discounts, refunds and goods revenue per order.
    Delivery fee and packaging per order are held constant. Refund GMV is
    reported separately and never deducted from the supplied CM formula.
    """
    v, a, r, f = inputs.volume, inputs.aov, inputs.rider, inputs.fixed
    orders = b.orders * v
    gross = b.gross_gmv * a * v
    refunds = b.refund_gmv * a * v
    goods = b.goods_revenue * a * v
    fees = b.delivery_fees * v
    riders = b.rider_cost * r * v
    packaging = b.packaging_cost * v
    fixed = b.fixed_cost * f
    revenue = goods + fees
    variable = revenue - riders - packaging
    cm = variable - fixed
    unit = (b.goods_revenue * a + b.delivery_fees - b.rider_cost * r - b.packaging_cost) / b.orders if b.orders else None
    needed = fixed / unit if unit is not None and unit > 0 else None
    if fixed == 0 and unit is not None and unit >= 0:
        needed = 0.0
    # A zero-volume baseline provides no evidence of per-order economics.
    required_orders = math.ceil(needed - 1e-10) if needed is not None else None
    return {
        "orders": orders, "gross_gmv": gross, "net_gmv": gross + refunds,
        "discounts": b.discounts * a * v, "refund_gmv": refunds, "goods_revenue": goods,
        "delivery_fees": fees, "net_revenue": revenue, "rider_cost": riders,
        "packaging_cost": packaging, "variable_contribution": variable,
        "variable_contribution_per_order": unit, "fixed_cost": fixed,
        "contribution_margin": cm, "contribution_per_order": cm / orders if orders else None,
        "break_even_volume": needed, "break_even_orders": required_orders,
        "additional_orders": max(0, required_orders - orders) if required_orders is not None else None,
        "required_volume_multiplier": needed / b.orders if needed is not None and b.orders else None,
        "status": "Break-even" if abs(cm) < 0.005 else ("Profitable" if cm > 0 else "Loss-making"),
    }


def single_lever_thresholds(b: ScenarioBaseline, inputs: ScenarioInputs) -> dict:
    """Additional changes relative to the current scenario, all else fixed.

    A zero value means the scenario already breaks even. None means the
    lever cannot reach break-even under non-negative inputs.
    """
    result = calculate(b, inputs)
    loss = -result["contribution_margin"]
    if loss <= 0.005:
        return dict(volume_increase_pct=0.0, aov_increase_pct=0.0,
                    rider_reduction_pct=0.0, fixed_reduction_pct=0.0)
    def reduction(cost):
        return 100 * min(1, loss / cost) if cost > 0 and loss <= cost + 1e-8 else None
    volume = result["orders"]
    unit = result["variable_contribution_per_order"]
    return {
        "volume_increase_pct": 100 * loss / (volume * unit) if volume > 0 and unit is not None and unit > 0 else None,
        "aov_increase_pct": 100 * loss / result["goods_revenue"] if result["goods_revenue"] > 0 else None,
        "rider_reduction_pct": reduction(result["rider_cost"]),
        "fixed_reduction_pct": reduction(result["fixed_cost"]),
    }
