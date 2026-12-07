import asyncio

import main
from commercial_history_series import manager_commercial_history_series


OWNER_ID = "00000000-0000-0000-0000-000000000001"


def _patch(monkeypatch, rows):
    calls = []

    async def verify_owner(_authorization):
        return OWNER_ID

    async def admin(method, path, *, params=None, body=None):
        calls.append((method, path, params, body))
        return rows

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    return calls


def test_series_returns_only_allowlisted_metrics_and_sorts_at_database(monkeypatch):
    rows = [{
        "id": "snapshot-1",
        "captured_at": "2026-12-01T10:00:00+00:00",
        "period_start": "2026-09-01T00:00:00+00:00",
        "period_end": "2026-12-01T00:00:00+00:00",
        "minimum_distinct_users": 30,
        "data_status": "available",
        "indicators": {
            "distinct_consumers": 45,
            "events_analyzed": 90,
            "stores": [
                {"aggregate_sales_total_brl": 9000.0, "store_name": "Loja A"},
                {"aggregate_sales_total_brl": 3000.0, "store_name": "Loja B"},
            ],
            "private_user_id": "must-not-leak",
            "products": [{"product_name": "private product"}],
        },
    }]
    calls = _patch(monkeypatch, rows)

    result = asyncio.run(manager_commercial_history_series(
        period_days=365, limit=100, authorization="Bearer owner"
    ))

    assert result["count"] == 1
    point = result["points"][0]
    assert point["metrics"] == {
        "distinct_consumers": 45,
        "validated_purchase_events": 90,
        "aggregate_sales_total_brl": 12000.0,
    }
    assert "private_user_id" not in str(result)
    assert "private product" not in str(result)
    assert calls[0][0:2] == ("GET", "/rest/v1/manager_commercial_history")
    assert calls[0][2]["order"] == "captured_at.asc"


def test_series_preserves_empty_and_suppressed_status_without_chart_values(monkeypatch):
    _patch(monkeypatch, [
        {"id": "empty", "data_status": "empty", "minimum_distinct_users": 30, "indicators": {}},
        {"id": "suppressed", "data_status": "suppressed", "minimum_distinct_users": 30,
         "indicators": {"distinct_consumers": 12, "events_analyzed": 20}},
    ])

    result = asyncio.run(manager_commercial_history_series(authorization="Bearer owner"))

    assert [point["data_status"] for point in result["points"]] == ["empty", "suppressed"]
    assert all(point["metrics"] is None for point in result["points"])
    assert result["available_points"] == 0


def test_series_suppresses_available_snapshot_with_small_or_missing_cohort(monkeypatch):
    _patch(monkeypatch, [{
        "id": "bad-cohort",
        "data_status": "available",
        "minimum_distinct_users": 30,
        "indicators": {
            "distinct_consumers": 29,
            "events_analyzed": 200,
            "stores": [{"aggregate_sales_total_brl": 50000.0}],
        },
    }])

    result = asyncio.run(manager_commercial_history_series(authorization="Bearer owner"))

    assert result["points"][0]["data_status"] == "suppressed"
    assert result["points"][0]["metrics"] is None


def test_series_handles_missing_database_rows(monkeypatch):
    _patch(monkeypatch, None)

    result = asyncio.run(manager_commercial_history_series(authorization="Bearer owner"))

    assert result["points"] == []
    assert result["count"] == 0
    assert result["available_points"] == 0
