import asyncio

import main
from commercial_comparisons import manager_commercial_comparisons


OWNER_ID = "00000000-0000-0000-0000-000000000001"


def _base_result():
    return {
        "data_status": "available",
        "distinct_consumers": 45,
        "events_analyzed": 100,
        "minimum_distinct_users": 30,
        "period_start": "2026-09-08T00:00:00+00:00",
        "period_end": "2026-12-07T00:00:00+00:00",
        "stores": [
            {
                "store_id": "store-1", "store_name": "Mercado Centro", "brand": "Rede A",
                "state": "SP", "distinct_users": 35, "validated_purchase_events": 60,
                "aggregate_sales_total_brl": 6000.0,
            },
            {
                "store_id": "store-2", "store_name": "Mercado Norte", "brand": "Rede A",
                "state": "RJ", "distinct_users": 31, "validated_purchase_events": 40,
                "aggregate_sales_total_brl": 5000.0,
            },
            {
                "store_id": "store-3", "store_name": "Mercado Sul", "brand": "Rede B",
                "state": "PR", "distinct_users": 20, "validated_purchase_events": 20,
                "aggregate_sales_total_brl": 1800.0,
            },
        ],
        "regions": [
            {"state": "SP", "region": "Sudeste", "distinct_users": 35, "validated_purchase_events": 60, "stores_with_data": 1},
            {"state": "RJ", "region": "Sudeste", "distinct_users": 31, "validated_purchase_events": 40, "stores_with_data": 1},
            {"state": "PR", "region": "Sul", "distinct_users": 20, "validated_purchase_events": 20, "stores_with_data": 1},
        ],
        "products": [
            {"store_id": "store-1", "category": "Mercearia", "distinct_users": 35},
            {"store_id": "store-2", "category": "Mercearia", "distinct_users": 31},
            {"store_id": "store-3", "category": "Hortifruti", "distinct_users": 30},
        ],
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


def test_store_comparison_returns_only_aggregated_store_metrics(monkeypatch):
    calls = _patch(monkeypatch, _base_result())

    result = asyncio.run(manager_commercial_comparisons(
        dimension="store", period_days=90, authorization="Bearer owner"
    ))

    assert result["data_status"] == "available"
    assert result["count"] == 2
    assert result["comparisons"][0]["name"] == "Mercado Centro"
    assert result["comparisons"][0]["average_ticket_brl"] == 100.0
    assert "distinct_consumers" not in result["comparisons"][0]
    assert calls[0][1] == "/rest/v1/rpc/justpay_manager_commercial_intelligence"
    assert calls[0][2]["p_minimum_users"] == 30


def test_network_comparison_groups_stores_without_summing_unique_consumers(monkeypatch):
    _patch(monkeypatch, _base_result())

    result = asyncio.run(manager_commercial_comparisons(
        dimension="network", period_days=90, authorization="Bearer owner"
    ))

    assert result["count"] == 1
    rede_a = next(item for item in result["comparisons"] if item["name"] == "Rede A")
    assert rede_a["stores_count"] == 2
    assert rede_a["validated_purchase_events"] == 100
    assert rede_a["aggregate_sales_total_brl"] == 11000.0
    assert rede_a["average_ticket_brl"] == 110.0
    assert "distinct_consumers" not in rede_a


def test_region_comparison_groups_state_rows_and_respects_category_coverage(monkeypatch):
    _patch(monkeypatch, _base_result())

    result = asyncio.run(manager_commercial_comparisons(
        dimension="region", period_days=90, authorization="Bearer owner"
    ))
    sudeste = next(item for item in result["comparisons"] if item["name"] == "Sudeste")
    assert sudeste["states_count"] == 2
    assert sudeste["validated_purchase_events"] == 100

    category_result = asyncio.run(manager_commercial_comparisons(
        dimension="region", period_days=90, category="Mercearia", authorization="Bearer owner"
    ))
    assert category_result["data_status"] == "not_supported"
    assert category_result["comparisons"] == []


def test_comparison_returns_empty_without_real_consumer_data(monkeypatch):
    _patch(monkeypatch, {
        "data_status": "empty",
        "distinct_consumers": None,
        "minimum_distinct_users": 30,
        "stores": [], "regions": [], "products": [],
    })

    result = asyncio.run(manager_commercial_comparisons(
        dimension="store", period_days=90, authorization="Bearer owner"
    ))

    assert result["data_status"] == "empty"
    assert result["comparisons"] == []
    assert result["count"] == 0
    assert "compras reais" in result["message"]



def test_store_and_region_rows_below_30_are_suppressed(monkeypatch):
    _patch(monkeypatch, _base_result())

    stores = asyncio.run(manager_commercial_comparisons(
        dimension="store", period_days=90, authorization="Bearer owner"
    ))
    regions = asyncio.run(manager_commercial_comparisons(
        dimension="region", period_days=90, authorization="Bearer owner"
    ))

    assert all(item["id"] != "store-3" for item in stores["comparisons"])
    assert all(item["name"] != "Sul" for item in regions["comparisons"])


def test_global_cohort_below_30_suppresses_all_comparisons(monkeypatch):
    payload = _base_result()
    payload["distinct_consumers"] = 29
    _patch(monkeypatch, payload)

    result = asyncio.run(manager_commercial_comparisons(
        dimension="network", period_days=90, authorization="Bearer owner"
    ))

    assert result["data_status"] == "suppressed"
    assert result["comparisons"] == []
    assert result["count"] == 0


def test_city_and_brand_filters_restrict_comparisons_to_matching_stores(monkeypatch):
    payload = _base_result()

    async def verify_owner(_authorization):
        return OWNER_ID

    async def admin(method, path, *, params=None, body=None):
        if path == "/rest/v1/rpc/justpay_manager_commercial_intelligence":
            return payload
        if path == "/rest/v1/justpay_stores":
            return [
                {"id": "store-1", "city": "São Paulo", "state": "SP", "brand": "Rede A"},
                {"id": "store-2", "city": "Niterói", "state": "RJ", "brand": "Rede A"},
            ]
        raise AssertionError(f"Unexpected admin request: {path}")

    monkeypatch.setattr(main, "_verify_manager_owner", verify_owner)
    monkeypatch.setattr(main, "_admin_request", admin)

    result = asyncio.run(manager_commercial_comparisons(
        dimension="store", period_days=90, city="São Paulo", brand="Rede A",
        authorization="Bearer owner"
    ))

    assert result["count"] == 1
    assert result["comparisons"][0]["id"] == "store-1"
    assert result["filters"]["city"] == "São Paulo"
    assert result["filters"]["brand"] == "Rede A"


def test_city_and_brand_filters_are_rejected_for_state_or_region_rollups(monkeypatch):
    _patch(monkeypatch, _base_result())

    result = asyncio.run(manager_commercial_comparisons(
        dimension="region", period_days=90, city="São Paulo",
        authorization="Bearer owner"
    ))

    assert result["data_status"] == "not_supported"
    assert result["comparisons"] == []
    assert "supermercado ou rede" in result["message"]


def test_city_comparison_uses_warehouse_city_cohort_and_brand_slice(monkeypatch):
    payload = _base_result()
    payload["cities"] = [
        {
            "city": "São Paulo", "state": "SP", "distinct_users": 34,
            "validated_purchase_events": 70, "stores_with_data": 2,
            "aggregate_sales_total_brl": 7000.0,
        },
        {
            "city": "Niterói", "state": "RJ", "distinct_users": 29,
            "validated_purchase_events": 30, "stores_with_data": 1,
            "aggregate_sales_total_brl": 2500.0,
        },
    ]
    payload["city_brands"] = [
        {
            "city": "São Paulo", "state": "SP", "brand": "Rede A",
            "distinct_users": 32, "validated_purchase_events": 60,
            "stores_with_data": 2, "aggregate_sales_total_brl": 6000.0,
        },
        {
            "city": "São Paulo", "state": "SP", "brand": "Rede B",
            "distinct_users": 20, "validated_purchase_events": 10,
            "stores_with_data": 1, "aggregate_sales_total_brl": 500.0,
        },
    ]
    _patch(monkeypatch, payload)

    result = asyncio.run(manager_commercial_comparisons(
        dimension="city", period_days=90, state="SP", authorization="Bearer owner"
    ))

    assert result["data_status"] == "available"
    assert result["count"] == 1
    assert result["comparisons"][0]["name"] == "São Paulo"
    assert result["comparisons"][0]["validated_purchase_events"] == 70
    assert result["comparisons"][0]["average_ticket_brl"] == 100.0

    brand_result = asyncio.run(manager_commercial_comparisons(
        dimension="city", period_days=90, brand="Rede A", authorization="Bearer owner"
    ))
    assert brand_result["count"] == 1
    assert brand_result["comparisons"][0]["brand"] == "Rede A"
    assert brand_result["comparisons"][0]["average_ticket_brl"] == 100.0


def test_city_comparison_suppresses_city_cohorts_below_30(monkeypatch):
    payload = _base_result()
    payload["cities"] = [
        {
            "city": "Niterói", "state": "RJ", "distinct_users": 29,
            "validated_purchase_events": 30, "stores_with_data": 1,
            "aggregate_sales_total_brl": 2500.0,
        }
    ]
    payload["city_brands"] = []
    _patch(monkeypatch, payload)

    result = asyncio.run(manager_commercial_comparisons(
        dimension="city", period_days=90, authorization="Bearer owner"
    ))

    assert result["data_status"] == "insufficient_coverage"
    assert result["comparisons"] == []
