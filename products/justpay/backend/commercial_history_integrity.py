"""Read-only integrity audit for JustPay Manager historical snapshots."""
from __future__ import annotations
import hashlib
import json
from datetime import datetime
from math import isfinite
from fastapi import APIRouter, Header

router = APIRouter()
MINIMUM_COHORT = 30
_ALLOWED_TOP = {"period_start", "period_end", "stores", "regions", "cities", "city_brands", "products", "distinct_consumers", "events_analyzed", "minimum_distinct_users", "data_status", "message"}
_ALLOWED_GROUP = {"store_id", "store_name", "brand", "city", "state", "region", "latitude", "longitude", "distinct_users", "validated_purchase_events", "aggregate_sales_total_brl", "last_purchase_at", "stores_with_data", "product_name", "category", "quantity_total", "average_unit_price_brl", "price_band_low_brl", "price_band_high_brl"}
_FORBIDDEN_PARTS = ("user_id", "consumer_id", "email", "phone", "receipt_fingerprint", "receipt_image", "account_id", "household_id")

def _parse_datetime(value):
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None

def _walk_keys(value):
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key).lower()
            yield from _walk_keys(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk_keys(child)

def snapshot_integrity_issues(row):
    issues = []
    if not isinstance(row, dict):
        return ["snapshot_not_object"]
    start = _parse_datetime(row.get("period_start"))
    end = _parse_datetime(row.get("period_end"))
    if start is None or end is None or end <= start:
        issues.append("invalid_period")
    minimum = row.get("minimum_distinct_users")
    if not isinstance(minimum, int) or isinstance(minimum, bool) or minimum < MINIMUM_COHORT:
        issues.append("minimum_cohort_below_30")
    indicators = row.get("indicators")
    if not isinstance(indicators, dict):
        return sorted(set(issues + ["indicators_not_object"]))
    status = row.get("data_status")
    if status not in {"available", "empty", "suppressed"}:
        issues.append("invalid_data_status")
    if set(indicators) - _ALLOWED_TOP:
        issues.append("unknown_indicator_fields")
    if any(any(part in key for part in _FORBIDDEN_PARTS) for key in _walk_keys(indicators)):
        issues.append("possible_personal_data_field")
    if status == "available":
        cohort = indicators.get("distinct_consumers")
        events = indicators.get("events_analyzed")
        threshold = max(MINIMUM_COHORT, minimum if isinstance(minimum, int) else MINIMUM_COHORT)
        if not isinstance(cohort, int) or isinstance(cohort, bool) or cohort < threshold:
            issues.append("available_without_minimum_cohort")
        if not isinstance(events, int) or isinstance(events, bool) or events < 0:
            issues.append("invalid_validated_event_count")
        group_count = 0
        for key in ("stores", "regions", "cities", "city_brands", "products"):
            groups = indicators.get(key, [])
            if not isinstance(groups, list):
                issues.append("invalid_group_collection")
                continue
            group_count += len(groups)
            for group in groups:
                if not isinstance(group, dict):
                    issues.append("invalid_group_row")
                    continue
                distinct = group.get("distinct_users")
                if not isinstance(distinct, int) or isinstance(distinct, bool) or distinct < threshold:
                    issues.append("group_below_minimum_cohort")
                if set(group) - _ALLOWED_GROUP:
                    issues.append("unknown_group_fields")
                for field in ("aggregate_sales_total_brl", "average_unit_price_brl", "price_band_low_brl", "price_band_high_brl", "quantity_total", "latitude", "longitude"):
                    value = group.get(field)
                    if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value)):
                        issues.append("invalid_numeric_aggregate")
        if group_count == 0:
            issues.append("available_without_aggregate_groups")
    elif status in {"empty", "suppressed"}:
        if any(indicators.get(key) for key in ("stores", "regions", "cities", "city_brands", "products")):
            issues.append("nonavailable_status_contains_groups")
        if indicators.get("distinct_consumers") is not None or indicators.get("events_analyzed") is not None:
            issues.append("nonavailable_status_contains_counts")
    return sorted(set(issues))

def _fingerprint(row):
    payload = {key: row.get(key) for key in ("period_start", "period_end", "data_status", "indicators")}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(encoded).hexdigest()

@router.get("/api/manager/commercial-history/integrity")
async def manager_commercial_history_integrity(authorization: str | None = Header(default=None)):
    import main
    await main._verify_manager_owner(authorization)
    rows = await main._admin_request("GET", "/rest/v1/manager_commercial_history",
        params={"select": "id,period_start,period_end,captured_at,minimum_distinct_users,data_status,indicators", "order": "captured_at.desc", "limit": "5000"})
    snapshots = rows if isinstance(rows, list) else []
    invalid, fingerprints = [], {}
    for row in snapshots:
        if not isinstance(row, dict):
            continue
        issues = snapshot_integrity_issues(row)
        if issues:
            invalid.append({"snapshot_id": row.get("id"), "issues": issues})
        fingerprints.setdefault(_fingerprint(row), []).append(row.get("id"))
    duplicates = [{"snapshot_ids": ids} for ids in fingerprints.values() if len(ids) > 1]
    failed_periods = any("invalid_period" in item["issues"] for item in invalid)
    failed_cohorts = any(any(code in item["issues"] for code in ("minimum_cohort_below_30", "available_without_minimum_cohort", "group_below_minimum_cohort")) for item in invalid)
    failed_allowlist = any(any(code in item["issues"] for code in ("unknown_indicator_fields", "unknown_group_fields", "possible_personal_data_field")) for item in invalid)
    return {"status": "passed" if not invalid and not duplicates else "attention_required",
        "total_snapshots": len(snapshots), "valid_snapshots": len(snapshots) - len(invalid),
        "invalid_snapshots": len(invalid), "duplicate_payload_groups": len(duplicates),
        "invalid_records": invalid[:100], "duplicate_groups": duplicates[:100],
        "checks": {"period_coherence": "failed" if failed_periods else "passed",
            "minimum_cohort_30": "failed" if failed_cohorts else "passed",
            "aggregate_payload_allowlist": "failed" if failed_allowlist else "passed",
            "duplicate_payloads": "warning" if duplicates else "passed"},
        "message": "Auditoria somente leitura. Nenhum registro foi alterado ou excluído."}
