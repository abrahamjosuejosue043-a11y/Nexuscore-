import asyncio

import main
from commercial_indicators import manager_specific_indicators


OWNER_ID = "00000000-0000-0000-0000-000000000001"


def _payload():
    return {
        "data_status": "available",
        "minimum_distinct_users": 30,
        "distinct_consumers": 42,
        "purchase_events": 95,
        "categories": [
            {
                "category": "Mercearia", "distinct_users": 35, "purchase_events": 60,
                "sales_total_brl": 6000.0, "quantity_total": 120.0,
                "average_unit_price_brl": 50.0, "price_p25_brl": 40.0, "price_p75_brl": 60.0,
            },
            {
                "category": "Hortifruti", "distinct_users": 12, "purchase_events": 20,
                "sales_total_brl": 500.0, "quantity_total": 25.0,
                "average_unit_price_brl": 20.0, "price_p25_brl": 15.0, "price_p75_brl": 25.0,
            },
        ],
        "products": [
            {
                "category": "Mercearia", "product_name": "Arroz",
                "distinct_users": 32, "purchase_events": 45, "sales_total_brl": 3000.0,
                "quantity_total": 80.0, "average_unit_price_brl": 37.5,
                "price_p25_brl": 35.0, "price_p75_brl": 40.0,
            },
            {
                "category": "Mercearia", "product_name": "Café",
                "distinct_users": 18, "purchase_events": 20, "sales_total_brl": 900.0,
                "quantity_total": 20.0, "average_unit_price_brl": 45.0,
                "price_p25_brl": 40.0, "price_p75_brl": 50.0,
            },
        ],
        "filters": {"state": None, "city": None, "brand": None, "store_id": None, "category": None},
    }


def _patch(monkeypatch, payload):
    calls = []

    async def verify_owner(_authorization):
        return OWNER_ID

    async def admin(method, path, *, params=None, body=None):
        calls.append((method, path, body))
        return payload

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)
    return calls


def test_specific_indicators_return_only_groups_with_30_users(monkeypatch):
    calls = _patch(monkeypatch, _payload())

    result = asyncio.run(manager_specific_indicators(authorization="Bearer owner"))

    assert result["data_status"] == "available"
    assert result["distinct_consumers"] == 42
    assert [item["category"] for item in result["categories"]] == ["Mercearia"]
    assert [item["product_name"] for item in result["products"]] == ["Arroz"]
    assert calls[0][1] == "/rest/v1/rpc/justpay_manager_specific_indicators"
    assert calls[0][2]["p_minimum_users"] == 30


def test_specific_indicators_suppress_global_cohort_below_30(monkeypatch):
    payload = _payload()
    payload["distinct_consumers"] = 29
    _patch(monkeypatch, payload)

    result = asyncio.run(manager_specific_indicators(authorization="Bearer owner"))

    assert result["data_status"] == "suppressed"
    assert result["categories"] == []
    assert result["products"] == []
    assert result["distinct_consumers"] is None


def test_specific_indicators_keep_empty_production_state(monkeypatch):
    _patch(monkeypatch, {"data_status": "empty", "distinct_consumers": None})

    result = asyncio.run(manager_specific_indicators(authorization="Bearer owner"))

    assert result["data_status"] == "empty"
    assert result["categories"] == []
    assert result["products"] == []
    assert result["count"] == 0


def test_specific_indicators_pass_filters_to_warehouse(monkeypatch):
    calls = _patch(monkeypatch, _payload())
    store_id = "00000000-0000-0000-0000-000000000099"

    asyncio.run(manager_specific_indicators(
        state="SP", city="São Paulo", brand="Rede A", store_id=store_id,
        category="Mercearia", authorization="Bearer owner"
    ))

    body = calls[0][2]
    assert body["p_state"] == "SP"
    assert body["p_region"] is None
    assert body["p_city"] == "São Paulo"
    assert body["p_brand"] == "Rede A"
    assert body["p_store_id"] == store_id
    assert body["p_category"] == "Mercearia"


def test_specific_indicators_reject_invalid_store_id(monkeypatch):
    _patch(monkeypatch, _payload())

    try:
        asyncio.run(manager_specific_indicators(store_id="invalid", authorization="Bearer owner"))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 422
    else:
        raise AssertionError("Expected invalid store identifier to be rejected")
