import json
import pandas as pd
from .config import FILES


def load_inputs(base_dir=None):
    root = base_dir
    result = {}
    for name, path in FILES.items():
        actual = (root / path.name) if root is not None else path
        if name == "cost_sheet":
            with actual.open(encoding="utf-8") as handle:
                result[name] = json.load(handle)
        else:
            result[name] = pd.read_csv(actual)
    return result
