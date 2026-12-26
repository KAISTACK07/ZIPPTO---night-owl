"""Checks for the aggregate snapshot used by the public dashboard."""
import csv
import json
from pathlib import Path

from src.dashboard_data import AGGREGATE_CSV_FILES, AGGREGATE_JSON_FILES
from src.responsible_ai import FILES

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
PRIVATE_FIELDS = {"customer_id", "order_id", "parent_order_id", "rider_id",
                  "email", "phone", "address", "created_at", "created_at_ist"}


def test_public_tables_exclude_record_identifiers():
    tables = [OUT / name for name in AGGREGATE_CSV_FILES]
    tables.extend(ROOT / "reports" / "night_repeat" / f"{name}.csv" for name in FILES)
    for path in tables:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            header = next(csv.reader(stream))
        assert PRIVATE_FIELDS.isdisjoint(field.lower().strip() for field in header), path.name


def test_public_json_excludes_record_identifiers():
    def check_keys(record):
        assert PRIVATE_FIELDS.isdisjoint(key.lower().strip() for key in record)
        return record

    for name in AGGREGATE_JSON_FILES:
        json.loads((OUT / name).read_text(encoding="utf-8-sig"), object_hook=check_keys)


def test_published_reconciliation_is_complete():
    with (OUT / "sql_pandas_reconciliation.csv").open(encoding="utf-8-sig", newline="") as stream:
        checks = list(csv.DictReader(stream))
    assert sorted(int(row["question_id"]) for row in checks) == list(range(1, 13))
    for row in checks:
        assert row["validation_status"] == "PASS"
        assert 0 <= float(row["difference"]) <= float(row["tolerance"])
