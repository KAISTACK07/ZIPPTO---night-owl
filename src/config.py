from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
LAUNCH_AT = "2026-09-28T00:00:00+05:30"
NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 4
FILES = {name: DATA_DIR / f"{name}.csv" for name in ("orders", "customers", "stores", "riders", "experiment_assignment", "cost_rider_by_hour")}
FILES["cost_sheet"] = DATA_DIR / "cost_sheet.json"


def load_costs(path: Path | None = None) -> dict:
    with (path or FILES["cost_sheet"]).open(encoding="utf-8") as handle:
        return json.load(handle)
