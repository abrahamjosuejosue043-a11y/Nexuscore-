from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query, Response

router = APIRouter()


@router.get("/api/manager/indicators/specific")
async def manager_specific_indicators(
    period_days: Annotated[int, Query(ge=7, le=365)] = 90,
    state: Annotated[str | None, Query(min_length=2, max_length=2)] = None,
    region: Annotated[str | None, Query(min_length=3, max_length=20)] = None,
    city: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    brand: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    store_id: Annotated[str | None, Query(min_length=36, max_length=36)] = None,
    category: Annotated[str | None, Query(min_length=1, max_length=120)] = None,
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Owner-only price, category, demand and aggregate-consumption indicators."""
    import main

    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    await main._verify_manager_owner(authorization)

    parsed_store_id = None
    if store_id:
        try:
            parsed_store_id = str(UUID(store_id))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Identificador de supermercado inválido.") from exc

    period_end = datetime.now(timezone.utc)
    period_start = period_end - timedelta(days=period_days)
    result = await main._admin_request(
        "POST",
        "/rest/v1/rpc/justpay_manager_specific_indicators",
        body={
            "p_minimum_users": main.MINIMUM_COMMERCIAL_COHORT,
            "p_period_start": period_start.isoformat(),
            "p_period_end": period_end.isoformat(),
            "p_state": state,
            "p_city": city,
            "p_brand": brand,
            "p_store_id": parsed_store_id,
            "p_category": category,
            "p_region": region,
        },
    )
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida dos indicadores comerciais específicos.")

    status = result.get("data_status", "empty")
    if status not in {"available", "suppressed", "empty"}:
        status = "empty"
    distinct_users = result.get("distinct_consumers")
    if status == "available" and (
        not isinstance(distinct_users, int)
        or isinstance(distinct_users, bool)
        or distinct_users < main.MINIMUM_COMMERCIAL_COHORT
    ):
        status = "suppressed"

    if status != "available":
        return {
            "data_status": status,
            "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
            "distinct_consumers": None,
            "purchase_events": None,
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "categories": [],
            "products": [],
            "count": 0,
            "filters": {"state": state, "region": region, "city": city, "brand": brand, "store_id": parsed_store_id, "category": category},
            "message": (
                "Ainda não existem compras reais validadas e consentidas para este recorte."
                if status == "empty"
                else "A amostra não atende ao limite mínimo de privacidade. Indicadores suprimidos."
            ),
        }

    categories = [
        item for item in (result.get("categories") if isinstance(result.get("categories"), list) else [])
        if isinstance(item, dict)
        and isinstance(item.get("distinct_users"), int)
        and not isinstance(item.get("distinct_users"), bool)
        and item["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
    ]
    products = [
        item for item in (result.get("products") if isinstance(result.get("products"), list) else [])
        if isinstance(item, dict)
        and isinstance(item.get("distinct_users"), int)
        and not isinstance(item.get("distinct_users"), bool)
        and item["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
    ]
    return {
        "data_status": "available" if categories or products else "suppressed",
        "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
        "distinct_consumers": distinct_users,
        "purchase_events": result.get("purchase_events"),
        "period_start": result.get("period_start", period_start.isoformat()),
        "period_end": result.get("period_end", period_end.isoformat()),
        "categories": categories,
        "products": products,
        "count": len(categories) + len(products),
        "filters": result.get("filters") if isinstance(result.get("filters"), dict) else {},
        "message": result.get("message", ""),
    }
