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
    assert result["module_status"]["basket_affinity"] == "empty"
    assert result["analytics_modules"]["basket_affinity"]["status"] == "empty"
    assert result["report_metadata"]["report_version"] == "2.0"
    assert calls[0][1] == "/rest/v1/rpc/justpay_manager_commercial_intelligence"
    assert calls[0][2]["p_minimum_users"] == 30
    assert calls[1][0] == "POST"
    assert calls[1][1] == "/rest/v1/manager_commercial_reports"
    assert calls[1][2]["owner_user_id"] == "00000000-0000-0000-0000-000000000001"
    assert calls[1][2]["report_payload"]["report_metadata"]["report_id"] == result["report_metadata"]["report_id"]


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
    assert result["module_status"]["executive_kpis"] == "insufficient_sample"
    assert result["analytics_modules"]["executive_kpis"]["status"] == "insufficient_sample"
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


def test_report_pdf_export_requires_owner_and_returns_pdf(monkeypatch):
    from shopper_insights_reports import manager_shopper_insights_report_pdf

    async def verify_owner(_authorization):
        return "00000000-0000-0000-0000-000000000001"

    async def admin(method, path, *, params=None, body=None):
        assert method == "GET"
        assert path == "/rest/v1/manager_commercial_reports"
        assert params["owner_user_id"] == "eq.00000000-0000-0000-0000-000000000001"
        return [{
            "report_payload": {
                "report_metadata": {
                    "report_id": "00000000-0000-0000-0000-000000000002",
                    "report_version": "2.0", "period": "2026-11-01_to_2026-11-30",
                    "data_status": "empty", "minimum_distinct_users": 30,
                },
                "executive_kpis": {
                    "average_ticket_brl": None, "validated_purchase_events": None,
                    "aggregate_sales_total_brl": None, "stores_included": None,
                    "distinct_consumers": None,
                },
                "product_performance": [],
                "module_status": {"basket_affinity": "empty"},
                "analytics_modules": {"basket_affinity": {"status": "empty", "metrics": {"rules": []}}},
                "methodology": {"minimum_distinct_consumers": 30, "limitations": ["Sem dados reais."]},
                "message": "Sem dados.",
            }
        }]

    async def audit(*_args, **_kwargs):
        return None

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    monkeypatch.setattr(main, "_write_manager_audit", audit)

    response = asyncio.run(manager_shopper_insights_report_pdf(
        "00000000-0000-0000-0000-000000000002", "Bearer owner"
    ))

    assert response.media_type == "application/pdf"
    assert response.body.startswith(b"%PDF")
    assert b"Shopper Insights" in response.body


def test_report_json_export_is_owner_scoped_and_audited(monkeypatch):
    from shopper_insights_reports import manager_shopper_insights_report_json

    calls = []
    audit_calls = []

    async def verify_owner(_authorization):
        return "00000000-0000-0000-0000-000000000001"

    async def admin(method, path, *, params=None, body=None):
        calls.append((method, path, params))
        return [{"report_payload": {"report_metadata": {"report_id": "00000000-0000-0000-0000-000000000002"}}}]

    async def audit(*args, **kwargs):
        audit_calls.append((args, kwargs))

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    monkeypatch.setattr(main, "_write_manager_audit", audit)

    response = asyncio.run(manager_shopper_insights_report_json(
        "00000000-0000-0000-0000-000000000002", "Bearer owner"
    ))

    assert response.status_code == 200
    assert calls[0][2]["owner_user_id"] == "eq.00000000-0000-0000-0000-000000000001"
    assert audit_calls[0][0][1] == "export_json"
