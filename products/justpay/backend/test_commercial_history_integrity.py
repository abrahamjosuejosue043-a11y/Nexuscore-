import asyncio
import main
from commercial_history_integrity import manager_commercial_history_integrity, snapshot_integrity_issues

OWNER_ID = "00000000-0000-0000-0000-000000000001"

def valid_snapshot(snapshot_id="snapshot-1"):
    return {"id": snapshot_id, "period_start": "2026-09-01T00:00:00+00:00",
        "period_end": "2026-12-01T00:00:00+00:00", "captured_at": "2026-12-01T10:00:00+00:00",
        "minimum_distinct_users": 30, "data_status": "available",
        "indicators": {"distinct_consumers": 45, "events_analyzed": 90,
            "stores": [{"store_name": "Loja A", "distinct_users": 45,
                "validated_purchase_events": 90, "aggregate_sales_total_brl": 12000.0}],
            "regions": [], "cities": [], "city_brands": [], "products": []}}

def test_valid_snapshot_passes():
    assert snapshot_integrity_issues(valid_snapshot()) == []

def test_invalid_period_is_detected():
    row = valid_snapshot()
    row["period_end"] = row["period_start"]
    assert "invalid_period" in snapshot_integrity_issues(row)

def test_global_cohort_below_30_is_detected():
    row = valid_snapshot()
    row["indicators"]["distinct_consumers"] = 29
    assert "available_without_minimum_cohort" in snapshot_integrity_issues(row)

def test_group_cohort_below_30_is_detected():
    row = valid_snapshot()
    row["indicators"]["stores"][0]["distinct_users"] = 29
    assert "group_below_minimum_cohort" in snapshot_integrity_issues(row)

def test_personal_data_keys_are_rejected():
    row = valid_snapshot()
    row["indicators"]["consumer_user_id"] = "must-not-be-stored"
    assert "possible_personal_data_field" in snapshot_integrity_issues(row)

def test_duplicate_payloads_are_reported_without_mutation(monkeypatch):
    async def verify_owner(_authorization):
        return OWNER_ID
    async def admin(method, path, *, params=None, body=None):
        assert (method, path) == ("GET", "/rest/v1/manager_commercial_history")
        return [valid_snapshot("one"), valid_snapshot("two")]
    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    result = asyncio.run(manager_commercial_history_integrity(authorization="Bearer owner"))
    assert result["status"] == "attention_required"
    assert result["duplicate_payload_groups"] == 1
    assert "Nenhum registro foi alterado" in result["message"]

def test_empty_history_is_valid(monkeypatch):
    async def verify_owner(_authorization):
        return OWNER_ID
    async def admin(method, path, *, params=None, body=None):
        return []
    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    result = asyncio.run(manager_commercial_history_integrity(authorization="Bearer owner"))
    assert result["status"] == "passed"
    assert result["total_snapshots"] == 0
