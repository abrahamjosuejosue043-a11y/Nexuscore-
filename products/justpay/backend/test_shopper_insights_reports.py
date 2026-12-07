import asyncio

import main
from shopper_insights_reports import manager_shopper_insights_report


def _patch(monkeypatch, payload):
    calls = []

    async def verify_owner(_authorization):
        return "00000000-0000-0000-0000-000000000001"

    async def admin(method, path, *, params=None, body=None):
        calls.append((method, path, body))
        return payload

    async def audit(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    monkeypatch.setattr(main, "_write_manager_audit", audit)
    return calls


def test_report_returns_empty_state_without_inventing_kpis(monkeypatch):
    calls = _patch(monkeypatch, {
        "data_status": "empty", "stores": [], "products": [],
        "distinct_consumers": None, "events_analyzed": None,
    })

    result = asyncio.run(manager_shopper_insights_report(
        period_days=90, authorization="Bearer owner"
    ))

    assert result["report_metadata"]["data_status"] == "empty"
    assert result["report_metadata"]["sample_size_receipts"] is None
    assert result["executive_kpis"]["average_ticket_brl"] is None
    assert result["executive_kpis"]["aggregate_sales_total_brl"] is None
    assert result["product_performance"] == []
    assert result["module_status"]["basket_affinity"] == "not_supported"
    assert calls[0][1] == "/rest/v1/rpc/justpay_manager_commercial_intelligence"
    assert calls[0][2]["p_minimum_users"] == 30
    assert calls[1][0] == "POST"
    assert calls[1][1] == "/rest/v1/manager_commercial_reports"
    assert calls[1][3]["owner_user_id"] == "00000000-0000-0000-0000-000000000001"
    assert calls[1][3]["report_payload"]["report_metadata"]["report_id"] == result["report_metadata"]["report_id"]


def test_report_uses_only_verified_cohort_safe_store_and_product_rows(monkeypatch):
    calls = _patch(monkeypatch, {
        "data_status": "available",
        "distinct_consumers": 42,
        "events_analyzed": 110,
        "stores": [
            {
                "store_id": "store-1", "store_name": "Loja Centro", "brand": "Rede A",
                "city": "Campinas", "state": "SP", "distinct_users": 35,
                "validated_purchase_events": 100, "aggregate_sales_total_brl": 5000.0,
            },
            {
                "store_id": "store-2", "store_name": "Loja Pequena", "brand": "Rede A",
                "city": "Campinas", "state": "SP", "distinct_users": 12,
                "validated_purchase_events": 10, "aggregate_sales_total_brl": 300.0,
            },
        ],
        "products": [
            {
                "store_id": "store-1", "store_name": "Loja Centro", "product_name": "Arroz 5kg",
                "category": "Mercearia", "distinct_users": 33, "quantity_total": 40,
                "average_unit_price_brl": 28.5, "price_band_low_brl": 25.0,
                "price_band_high_brl": 31.0,
            },
            {
                "store_id": "store-1", "store_name": "Loja Centro", "product_name": "Item suprimido",
                "category": "Mercearia", "distinct_users": 8, "quantity_total": 9,
                "average_unit_price_brl": 2.0,
            },
        ],
        "cities": [{"city": "Campinas", "state": "SP", "distinct_users": 35}],
    })

    result = asyncio.run(manager_shopper_insights_report(
        period_days=30, state="sp", city="Campinas", authorization="Bearer owner"
    ))

    assert result["report_metadata"]["data_status"] == "available"
    assert result["report_metadata"]["sample_size_receipts"] == 100
    assert result["executive_kpis"]["average_ticket_brl"] == 50.0
    assert result["executive_kpis"]["aggregate_sales_total_brl"] == 5000.0
    assert result["executive_kpis"]["stores_included"] == 1
    assert [row["product"] for row in result["product_performance"]] == ["Arroz 5kg"]
    assert result["report_metadata"]["filters"]["state"] == "SP"
    assert calls[0][2]["p_minimum_users"] == 30


def test_report_suppresses_rows_below_minimum_cohort(monkeypatch):
    _patch(monkeypatch, {
        "data_status": "available",
        "distinct_consumers": 29,
        "stores": [{
            "store_id": "store-1", "store_name": "Loja A", "state": "SP",
            "distinct_users": 29, "validated_purchase_events": 200,
            "aggregate_sales_total_brl": 90000.0,
        }],
        "products": [],
    })

    result = asyncio.run(manager_shopper_insights_report(
        period_days=90, authorization="Bearer owner"
    ))

    assert result["report_metadata"]["data_status"] == "insufficient_coverage"
    assert result["executive_kpis"]["aggregate_sales_total_brl"] is None
    assert result["executive_kpis"]["average_ticket_brl"] is None
    assert result["report_metadata"]["sample_size_receipts"] is None


def test_category_filter_never_reuses_all_store_sales_as_category_sales(monkeypatch):
    _patch(monkeypatch, {
        "data_status": "available",
        "distinct_consumers": 40,
        "stores": [{
            "store_id": "store-1", "store_name": "Loja A", "state": "SP",
            "distinct_users": 40, "validated_purchase_events": 100,
            "aggregate_sales_total_brl": 10000.0,
        }],
        "products": [{
            "store_id": "store-1", "store_name": "Loja A", "product_name": "Arroz",
            "category": "Mercearia", "distinct_users": 35, "quantity_total": 20,
            "average_unit_price_brl": 25.0,
        }],
    })

    result = asyncio.run(manager_shopper_insights_report(
        period_days=90, category="Mercearia", authorization="Bearer owner"
    ))

    assert result["report_metadata"]["data_status"] == "available"
    assert result["report_metadata"]["sample_size_receipts"] is None
    assert result["report_metadata"]["sample_size_consumers"] is None
    assert result["executive_kpis"]["average_ticket_brl"] is None
    assert result["executive_kpis"]["aggregate_sales_total_brl"] is None
    assert result["module_status"]["executive_kpis"] == "not_supported"
    assert len(result["product_performance"]) == 1


def test_report_history_is_scoped_to_verified_owner(monkeypatch):
    from shopper_insights_reports import manager_shopper_insights_report_history

    calls = []

    async def verify_owner(_authorization):
        return "00000000-0000-0000-0000-000000000001"

    async def admin(method, path, *, params=None, body=None):
        calls.append((method, path, params))
        return [{"report_id": "00000000-0000-0000-0000-000000000002", "data_status": "empty"}]

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)

    result = asyncio.run(manager_shopper_insights_report_history(
        limit=20, authorization="Bearer owner"
    ))

    assert result["count"] == 1
    assert calls[0][1] == "/rest/v1/manager_commercial_reports"
    assert calls[0][2]["owner_user_id"] == "eq.00000000-0000-0000-0000-000000000001"


def test_report_detail_rejects_non_uuid_report_id(monkeypatch):
    import pytest
    from fastapi import HTTPException
    from shopper_insights_reports import manager_shopper_insights_report_detail

    async def verify_owner(_authorization):
        return "00000000-0000-0000-0000-000000000001"

    async def admin(*_args, **_kwargs):
        raise AssertionError("Database must not be queried for an invalid report id")

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(manager_shopper_insights_report_detail("not-a-uuid", "Bearer owner"))
    assert exc.value.status_code == 422
