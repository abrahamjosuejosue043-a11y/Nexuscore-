from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Query, Response

router = APIRouter()


@router.get("/api/manager/comparisons")
async def manager_commercial_comparisons(
    dimension: Annotated[str, Query(pattern="^(store|network|state|region|city)$")] = "store",
    period_days: Annotated[int, Query(ge=7, le=365)] = 90,
    category: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    state: Annotated[str | None, Query(min_length=2, max_length=2)] = None,
    region: Annotated[str | None, Query(min_length=3, max_length=20)] = None,
    city: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    brand: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Compare privacy-safe commercial aggregates for authorized Manager owners."""
    import main

    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    await main._verify_manager_owner(authorization)

    period_end = datetime.now(timezone.utc)
    period_start = period_end - timedelta(days=period_days)
    result = await main._admin_request(
        "POST",
        "/rest/v1/rpc/justpay_manager_commercial_intelligence",
        body={
            "p_minimum_users": main.MINIMUM_COMMERCIAL_COHORT,
            "p_period_start": period_start.isoformat(),
            "p_period_end": period_end.isoformat(),
        },
    )
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida do motor de inteligência comercial.")

    status = result.get("data_status", "empty")
    if status not in {"available", "suppressed", "empty"}:
        status = "empty"
    if status == "available" and not main._has_minimum_commercial_cohort(result):
        status = "suppressed"
    if status != "available":
        return {
            "dimension": dimension, "data_status": status,
            "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
            "period_start": period_start.isoformat(), "period_end": period_end.isoformat(),
            "comparisons": [], "count": 0,
            "message": (
                "Ainda não existem compras reais validadas e consentidas para comparar."
                if status == "empty"
                else "A amostra não atende ao limite mínimo de privacidade. Comparações suprimidas."
            ),
        }

    # Defense in depth: the warehouse filters each subgroup, and the API rechecks it
    # before returning any comparison row.
    stores = [
        row for row in (result.get("stores") if isinstance(result.get("stores"), list) else [])
        if isinstance(row, dict)
        and isinstance(row.get("distinct_users"), int)
        and row["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
    ]
    regions = [
        row for row in (result.get("regions") if isinstance(result.get("regions"), list) else [])
        if isinstance(row, dict)
        and isinstance(row.get("distinct_users"), int)
        and row["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
    ]
    products = [
        row for row in (result.get("products") if isinstance(result.get("products"), list) else [])
        if isinstance(row, dict)
        and isinstance(row.get("distinct_users"), int)
        and row["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
    ]
    category_key = category.strip().casefold() if category else None

    state_to_region = {
        "AC": "Norte", "AP": "Norte", "AM": "Norte", "PA": "Norte", "RO": "Norte", "RR": "Norte", "TO": "Norte",
        "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste",
        "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
        "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MT": "Centro-Oeste", "MS": "Centro-Oeste",
        "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
        "PR": "Sul", "RS": "Sul", "SC": "Sul",
    }

    comparisons = []
    if (city or brand) and dimension in {"state", "region"}:
        return {
            "dimension": dimension, "data_status": "not_supported",
            "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
            "period_start": result.get("period_start", period_start.isoformat()),
            "period_end": result.get("period_end", period_end.isoformat()),
            "city": city, "brand": brand, "comparisons": [], "count": 0,
            "message": "Filtros de cidade e bandeira são aplicáveis às comparações por supermercado ou rede; escolha uma dessas dimensões.",
        }
    city_store_ids = None
    if city and dimension != "city":
        metadata = await main._admin_request(
            "GET",
            "/rest/v1/justpay_stores",
            params={
                "select": "id,city,state,brand",
                "active": "eq.true",
                "verification_status": "eq.verified",
                "city": f"ilike.{city}",
                "limit": "5000",
            },
        )
        city_store_ids = {
            str(item.get("id")) for item in metadata
            if isinstance(item, dict)
            and str(item.get("city") or "").strip().casefold() == city.strip().casefold()
            and (not state or str(item.get("state") or "").upper() == state.upper())
            and (not brand or str(item.get("brand") or "").strip().casefold() == brand.strip().casefold())
        } if isinstance(metadata, list) else set()

    if category_key and dimension != "store":
        return {
            "dimension": dimension, "data_status": "not_supported",
            "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
            "period_start": result.get("period_start", period_start.isoformat()),
            "period_end": result.get("period_end", period_end.isoformat()),
            "category": category, "comparisons": [], "count": 0,
            "message": "Comparação por categoria está disponível por supermercado; redes e regiões exigem agregação categorial dedicada no warehouse.",
        }

    if category_key:
        store_lookup = {str(row.get("store_id")): row for row in stores if isinstance(row, dict)}
        grouped = {}
        for item in products:
            if (
                not isinstance(item, dict)
                or str(item.get("category") or "").strip().casefold() != category_key
                or not isinstance(item.get("distinct_users"), int)
                or item["distinct_users"] < main.MINIMUM_COMMERCIAL_COHORT
            ):
                continue
            store_id = str(item.get("store_id") or "")
            store = store_lookup.get(store_id)
            if not store:
                continue
            store_state = str(store.get("state") or "").upper()
            if state and store_state != state.upper():
                continue
            if region and state_to_region.get(store_state, "").casefold() != region.casefold():
                continue
            if city_store_ids is not None and store_id not in city_store_ids:
                continue
            if brand and str(store.get("brand") or "").strip().casefold() != brand.strip().casefold():
                continue
            quantity = float(item.get("quantity_total") or 0)
            row = grouped.setdefault(store_id, {
                "id": store_id, "name": store.get("store_name"), "state": store_state,
                "quantity_total": 0.0, "weighted_price_total": 0.0,
                "price_band_low_brl": None, "price_band_high_brl": None,
            })
            row["quantity_total"] += quantity
            row["weighted_price_total"] += quantity * float(item.get("average_unit_price_brl") or 0)
            low, high = item.get("price_band_low_brl"), item.get("price_band_high_brl")
            if low is not None:
                row["price_band_low_brl"] = low if row["price_band_low_brl"] is None else min(row["price_band_low_brl"], low)
            if high is not None:
                row["price_band_high_brl"] = high if row["price_band_high_brl"] is None else max(row["price_band_high_brl"], high)
        for row in grouped.values():
            quantity = row.pop("quantity_total")
            weighted_total = row.pop("weighted_price_total")
            row["quantity_total"] = round(quantity, 3)
            row["average_unit_price_brl"] = round(weighted_total / quantity, 2) if quantity else None
            comparisons.append(row)
        comparisons.sort(key=lambda row: (row["average_unit_price_brl"] or 0, row["name"] or ""))
    elif dimension in {"store", "network"}:
        grouped = {}
        for item in stores:
            if not isinstance(item, dict):
                continue
            store_state = str(item.get("state") or "").upper()
            if state and store_state != state.upper():
                continue
            if region and state_to_region.get(store_state, "").casefold() != region.casefold():
                continue
            store_id = str(item.get("store_id") or "")
            if city_store_ids is not None and store_id not in city_store_ids:
                continue
            if brand and str(item.get("brand") or "").strip().casefold() != brand.strip().casefold():
                continue
            key = store_id if dimension == "store" else str(item.get("brand") or "").strip()
            if not key:
                continue
            row = grouped.setdefault(key, {
                "id": key,
                "name": item.get("store_name") if dimension == "store" else item.get("brand"),
                "stores_count": 0, "validated_purchase_events": 0,
                "aggregate_sales_total_brl": 0.0,
            })
            row["stores_count"] += 1
            row["validated_purchase_events"] += int(item.get("validated_purchase_events") or 0)
            row["aggregate_sales_total_brl"] += float(item.get("aggregate_sales_total_brl") or 0)
        for row in grouped.values():
            events = row["validated_purchase_events"]
            row["average_ticket_brl"] = round(row["aggregate_sales_total_brl"] / events, 2) if events else None
            comparisons.append(row)
        comparisons.sort(key=lambda row: (row["aggregate_sales_total_brl"], row["name"] or ""), reverse=True)
    elif dimension == "city":
        # City-level unique-consumer counts come directly from the warehouse.
        # Never sum store-level distinct_users: the same consumer may shop at
        # multiple stores in one city.
        city_rows = result.get("city_brands" if brand else "cities")
        city_rows = city_rows if isinstance(city_rows, list) else []
        for item in city_rows:
            if not isinstance(item, dict):
                continue
            city_name = str(item.get("city") or "").strip()
            city_state = str(item.get("state") or "").upper()
            if not city_name or not city_state:
                continue
            if not isinstance(item.get("distinct_users"), int) or item["distinct_users"] < main.MINIMUM_COMMERCIAL_COHORT:
                continue
            if state and city_state != state.upper():
                continue
            if region and state_to_region.get(city_state, "").casefold() != region.casefold():
                continue
            if city and city_name.casefold() != city.strip().casefold():
                continue
            if brand and str(item.get("brand") or "").strip().casefold() != brand.strip().casefold():
                continue
            events = int(item.get("validated_purchase_events") or 0)
            sales = float(item.get("aggregate_sales_total_brl") or 0)
            comparisons.append({
                "id": f"{city_name}|{city_state}",
                "name": city_name,
                "state": city_state,
                "brand": item.get("brand") if brand else None,
                "stores_count": int(item.get("stores_with_data") or 0),
                "validated_purchase_events": events,
                "aggregate_sales_total_brl": round(sales, 2),
                "average_ticket_brl": round(sales / events, 2) if events else None,
            })
        comparisons.sort(key=lambda row: (row["validated_purchase_events"], row["name"]), reverse=True)
    else:
        selected = [
            row for row in regions if isinstance(row, dict)
            and (not state or str(row.get("state") or "").upper() == state.upper())
            and (not region or str(row.get("region") or "").casefold() == region.casefold())
        ]
        grouped = {}
        for item in selected:
            key = str(item.get("state") or "") if dimension == "state" else str(item.get("region") or "")
            if not key:
                continue
            row = grouped.setdefault(key, {
                "id": key, "name": key, "states_count": 0,
                "stores_with_data": 0, "validated_purchase_events": 0,
            })
            row["states_count"] += 1 if dimension == "region" else 0
            row["stores_with_data"] += int(item.get("stores_with_data") or 0)
            row["validated_purchase_events"] += int(item.get("validated_purchase_events") or 0)
        comparisons = list(grouped.values())
        comparisons.sort(key=lambda row: (row["validated_purchase_events"], row["name"]), reverse=True)

    return {
        "dimension": dimension,
        "data_status": "available" if comparisons else "insufficient_coverage",
        "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
        "period_start": result.get("period_start", period_start.isoformat()),
        "period_end": result.get("period_end", period_end.isoformat()),
        "category": category,
        "filters": {"state": state.upper() if state else None, "region": region, "city": city, "brand": brand},
        "comparisons": comparisons,
        "count": len(comparisons),
        "message": (
            "Comparação calculada somente com grupos elegíveis e dados agregados."
            if comparisons
            else "Não há grupos suficientes para esta combinação de filtros. Nenhum valor foi estimado."
        ),
    }
