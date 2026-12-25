import pandas as pd


def validate_join(left, right, key, relationship="many_to_one"):
    if relationship == "many_to_one" and right[key].duplicated().any():
        raise ValueError(f"right side is not unique on {key}")
    merged = left.merge(right, on=key, how="left", validate=relationship, indicator=True)
    if len(merged) != len(left):
        raise ValueError("join changed left row count")
    return merged
