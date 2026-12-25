import re
import pandas as pd


def _city_lookup(stores):
    canonical = {re.sub(r"\s+", " ", str(city)).strip().casefold(): str(city).strip() for city in stores.city.dropna().unique()}
    aliases = {"bombay": "Mumbai", "bangalore": "Bengaluru", "blr": "Bengaluru", "gurgaon": "Gurugram", "hyd": "Hyderabad"}
    for alias, city in aliases.items():
        if city.casefold() in canonical:
            canonical[alias] = canonical[city.casefold()]
    return canonical


def normalize_city(value, city_lookup=None):
    if pd.isna(value):
        return pd.NA
    key = re.sub(r"\s+", " ", str(value)).strip().casefold()
    lookup = city_lookup or {"bombay":"Mumbai", "mumbai":"Mumbai", "bangalore":"Bengaluru", "blr":"Bengaluru", "bengaluru":"Bengaluru", "gurgaon":"Gurugram", "gurugram":"Gurugram", "hyd":"Hyderabad", "hyderabad":"Hyderabad"}
    return lookup.get(key, str(value).strip().title())


def normalize_timestamp(value, source_system):
    timestamp = pd.Timestamp(value)
    if timestamp.tzinfo is None:
        zone = "UTC" if str(source_system).strip().casefold() == "legacy_pos" else "Asia/Kolkata"
        timestamp = timestamp.tz_localize(zone)
    return timestamp.tz_convert("Asia/Kolkata")


def is_night(timestamp):
    return timestamp.hour < 4


def _canonical_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, bool):
        return bool(value)
    if isinstance(value, (int, float)):
        return float(value)
    return str(value).strip()


def clean_orders(orders, customers, stores, riders):
    raw = orders.copy()
    raw_count = len(raw)
    exact = raw.drop_duplicates().copy()
    exact_count = len(exact)
    city_lookup = _city_lookup(stores)
    exact["raw_created_at"] = exact.created_at
    exact["raw_city"] = exact.city
    exact["created_at_ist"] = [normalize_timestamp(ts, src) for ts, src in zip(exact.created_at, exact.source_system)]
    exact["city"] = exact.city.map(lambda value: normalize_city(value, city_lookup))
    exact["is_test"] = exact.is_test.astype(str).str.strip().str.casefold().isin(["true", "1", "yes"])
    exact["order_key"] = exact.order_id.astype(str).str.strip().str.upper()
    ignored = {"city", "created_at", "source_system", "raw_created_at", "raw_city", "created_at_ist", "order_key"}
    compare_cols = [col for col in raw.columns if col not in ignored]
    conflict_ids = []
    for order_id, group in exact.groupby("order_key", sort=False, dropna=False):
        if len(group) > 1:
            normalized = group[compare_cols].apply(lambda col: col.map(_canonical_value))
            if len(normalized.drop_duplicates()) > 1:
                conflict_ids.append(order_id)
    if conflict_ids:
        raise ValueError(f"Conflicting transactions for {len(conflict_ids)} order_id values: {conflict_ids[:10]}")
    logical = exact.drop_duplicates("order_key", keep="first").copy()
    logical_count = len(logical)
    logical["is_night"] = logical.created_at_ist.map(is_night)
    tests = logical[logical.is_test].copy()
    business = logical[~logical.is_test].copy()
    cancelled = business[business.status.eq("CANCELLED")].copy()
    refunds = business[business.status.eq("REFUNDED")].copy()
    refunds["parent_order_id"] = refunds.order_key.str.removesuffix("-R")
    delivered = business[business.status.eq("DELIVERED")].copy()

    delivered_ids = set(delivered.order_key)
    refunds["parent_order_found"] = refunds.parent_order_id.isin(delivered_ids)
    refund_by_parent = refunds.groupby("parent_order_id").gmv.sum()
    delivered["refund_gmv"] = delivered.order_key.map(refund_by_parent).fillna(0.0)

    audit = {
        "raw_rows": raw_count,
        "exact_duplicate_rows": raw_count - exact_count,
        "rows_after_exact_deduplication": exact_count,
        "additional_logical_duplicate_rows": exact_count - logical_count,
        "total_duplicate_rows_removed": raw_count - logical_count,
        "unique_events": logical_count,
        "test_events": len(tests),
        "non_test_events": len(business),
        "cancelled_events": len(cancelled),
        "refund_events": len(refunds),
        "delivered_events": len(delivered),
        "utc_timestamp_rows": int(raw.source_system.astype(str).str.casefold().eq("legacy_pos").sum()),
        "refund_gmv_total": float(-refunds.gmv.sum()),
        "refund_parent_missing_events": int((~refunds.parent_order_found).sum()),
        "conflicting_duplicate_order_ids": 0,
        "city_aliases_normalized": int((exact.raw_city.astype(str).str.strip() != exact.city.astype(str)).sum()),
        "duplicate_order_ids": int(exact.loc[exact.duplicated("order_key", keep=False), "order_key"].nunique()),
        "dimensions": {},
    }
    for column, dimension in (("customer_id", customers), ("store_id", stores), ("rider_id", riders)):
        invalid = ~delivered[column].isin(set(dimension[column]))
        delivered[f"valid_{column}"] = ~invalid
        audit["dimensions"][column] = {"invalid_foreign_keys": int(invalid.sum())}
    audit["reconciliation"] = [
        {"stage":"raw","rows":raw_count},
        {"stage":"exact_deduplicated","rows":exact_count},
        {"stage":"logical_deduplicated","rows":logical_count},
        {"stage":"non_test_events","rows":len(business)},
        {"stage":"cancelled_non_test","rows":len(cancelled)},
        {"stage":"refund_non_test","rows":len(refunds)},
        {"stage":"delivered_non_test","rows":len(delivered)},
    ]
    return delivered, refunds, audit
