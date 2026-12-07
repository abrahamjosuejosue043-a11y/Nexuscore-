from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Header, Query, Response

router = APIRouter()

_STATE_REGIONS = {
    "AC": "Norte", "AP": "Norte", "AM": "Norte", "PA": "Norte", "RO": "Norte", "RR": "Norte", "TO": "Norte",
    "AL": "Nordeste", "BA": "Nordeste", "CE": "Nordeste", "MA": "Nordeste", "PB": "Nordeste",
    "PE": "Nordeste", "PI": "Nordeste", "RN": "Nordeste", "SE": "Nordeste",
    "DF": "Centro-Oeste", "GO": "Centro-Oeste", "MT": "Centro-Oeste", "MS": "Centro-Oeste",
    "ES": "Sudeste", "MG": "Sudeste", "RJ": "Sudeste", "SP": "Sudeste",
    "PR": "Sul", "RS": "Sul", "SC": "Sul",
}


def _matches(value, expected):
    return not expected or str(value or "").strip().casefold() == expected.strip().casefold()


@router.get("/api/manager/reports/shopper-insights")
async def manager_shopper_insights_report(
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
    """Build a versioned Shopper Insights report from validated, consented, cohort-safe data."""
    import main
    from uuid import UUID

    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    actor_id = await main._verify_manager_owner(authorization)

    normalized_state = state.strip().upper() if state else None
    parsed_store_id = None
    if store_id:
        try:
            parsed_store_id = str(UUID(store_id))
        except ValueError as exc:
            from fastapi import HTTPException
            raise HTTPException(status_code=422, detail="Identificador de supermercado inválido.") from exc

    period_end = datetime.now(timezone.utc)
    period_start = period_end - timedelta(days=period_days)
    result = await main._admin_request(
        "POST", "/rest/v1/rpc/justpay_manager_commercial_intelligence",
        body={
            "p_minimum_users": main.MINIMUM_COMMERCIAL_COHORT,
            "p_period_start": period_start.isoformat(),
            "p_period_end": period_end.isoformat(),
        },
    )
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict):
        from fastapi import HTTPException
        raise HTTPException(status_code=502, detail="Resposta inválida do motor de inteligência comercial.")

    raw_stores = result.get("stores") if isinstance(result.get("stores"), list) else []
    stores = [
        row for row in raw_stores
        if isinstance(row, dict)
        and isinstance(row.get("distinct_users"), int)
        and not isinstance(row.get("distinct_users"), bool)
        and row["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
        and (not normalized_state or str(row.get("state") or "").upper() == normalized_state)
        and (not region or _matches(_STATE_REGIONS.get(str(row.get("state") or "").upper()), region))
        and _matches(row.get("city"), city)
        and _matches(row.get("brand"), brand)
        and (not parsed_store_id or str(row.get("store_id")) == parsed_store_id)
    ]

    store_ids = {str(row.get("store_id")) for row in stores}
    raw_products = result.get("products") if isinstance(result.get("products"), list) else []
    products = [
        row for row in raw_products
        if isinstance(row, dict)
        and str(row.get("store_id")) in store_ids
        and isinstance(row.get("distinct_users"), int)
        and not isinstance(row.get("distinct_users"), bool)
        and row["distinct_users"] >= main.MINIMUM_COMMERCIAL_COHORT
        and _matches(row.get("category"), category)
    ]

    eligible_events = sum(int(row.get("validated_purchase_events") or 0) for row in stores)
    aggregate_sales = round(sum(float(row.get("aggregate_sales_total_brl") or 0) for row in stores), 2)
    distinct_consumers = None
    if parsed_store_id and stores and not category:
        distinct_consumers = stores[0]["distinct_users"]
    elif city and not category:
        city_rows = result.get("city_brands" if brand else "cities")
        city_rows = city_rows if isinstance(city_rows, list) else []
        matching_cities = [row for row in city_rows if isinstance(row, dict)
                           and _matches(row.get("city"), city)
                           and (not normalized_state or str(row.get("state") or "").upper() == normalized_state)
                           and (not brand or _matches(row.get("brand"), brand))]
        # A city name without UF can be ambiguous; never select an arbitrary state.
        if len(matching_cities) == 1:
            matching_city = matching_cities[0]
            if int(matching_city.get("distinct_users") or 0) >= main.MINIMUM_COMMERCIAL_COHORT:
                distinct_consumers = matching_city["distinct_users"]
    elif normalized_state and not brand and not category:
        region_rows = result.get("regions") if isinstance(result.get("regions"), list) else []
        matching_state = next((row for row in region_rows if isinstance(row, dict)
                                and str(row.get("state") or "").upper() == normalized_state), None)
        if matching_state and int(matching_state.get("distinct_users") or 0) >= main.MINIMUM_COMMERCIAL_COHORT:
            distinct_consumers = matching_state["distinct_users"]
    data_status = "available" if stores else (
        "suppressed" if result.get("data_status") == "suppressed" else
        "empty" if result.get("data_status") == "empty" else "insufficient_coverage"
    )
    if category and stores and not products:
        data_status = "insufficient_coverage"
    if data_status != "available":
        eligible_events = 0
        aggregate_sales = 0.0
        products = []
        distinct_consumers = None

    # The current warehouse exposes category-level product price bands, not category-level
    # receipt totals. Do not reuse all-store sales or receipt counts when a category filter is set.
    if category:
        eligible_events = None
        aggregate_sales = None
        distinct_consumers = None
    average_ticket = round(aggregate_sales / eligible_events, 2) if eligible_events else None
    report_id = str(uuid4())
    filters = {
        "state": normalized_state, "region": region, "city": city,
        "brand": brand, "store_id": parsed_store_id, "category": category,
    }
    report = {
        "report_metadata": {
            "report_id": report_id,
            "report_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "period": f"{period_start.date().isoformat()}_to_{period_end.date().isoformat()}",
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "period_days": period_days,
            "filters": filters,
            "sample_size_receipts": eligible_events if data_status == "available" else None,
            "sample_size_consumers": distinct_consumers,
            "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
            "data_status": data_status,
            "source": "justpay_manager_commercial_intelligence",
        },
        "executive_kpis": {
            "average_ticket_brl": average_ticket,
            "validated_purchase_events": eligible_events if data_status == "available" else None,
            "aggregate_sales_total_brl": aggregate_sales if data_status == "available" else None,
            "stores_included": len(stores) if data_status == "available" and not category else None,
            "distinct_consumers": distinct_consumers,
        },
        "basket_affinity_rules": [],
        "competitor_benchmark": [],
        "temporal_heatmap": [],
        "product_performance": [
            {
                "store": row.get("store_name"),
                "product": row.get("product_name"),
                "category": row.get("category"),
                "distinct_consumers": row.get("distinct_users"),
                "quantity_total": row.get("quantity_total"),
                "average_unit_price_brl": row.get("average_unit_price_brl"),
                "price_band_low_brl": row.get("price_band_low_brl"),
                "price_band_high_brl": row.get("price_band_high_brl"),
            }
            for row in products
        ],
        "module_status": {
            "executive_kpis": "not_supported" if category and data_status == "available" else data_status,
            "product_performance": "available" if products else ("insufficient_coverage" if data_status == "available" else data_status),
            "basket_affinity": "not_supported",
            "share_of_wallet": "not_supported",
            "price_elasticity": "not_supported",
            "promotion_cannibalization": "not_supported",
            "temporal_heatmap": "not_supported",
            "churn_and_migration": "not_supported",
        },
        "methodology": {
            "validated_purchases_only": True,
            "consent_required": True,
            "minimum_distinct_consumers": main.MINIMUM_COMMERCIAL_COHORT,
            "small_cohorts_suppressed": True,
            "sales_total_scope": "Soma dos supermercados incluídos que atendem à coorte mínima; não inclui lojas suprimidas.",
            "average_ticket_formula": "Vendas agregadas incluídas / compras validadas incluídas.",
            "limitations": [
                "Afinidade de cesta, Share of Wallet, elasticidade, canibalização, heatmap temporal, churn e migração ainda não são calculados por este motor.",
                "A ausência de dados não é preenchida com estimativas.",
                "Consumidores não são somados entre supermercados para evitar dupla contagem; a cobertura só é informada quando o recorte tem contagem própria.",
                "Relatório é um artefato analítico interno; exportação e compartilhamento B2B exigem controles adicionais e aprovação de privacidade.",
            ],
        },
        "message": (
            "Relatório calculado com dados reais elegíveis."
            if data_status == "available"
            else "Não há dados reais elegíveis para este recorte. Nenhum resultado foi inventado."
        ),
    }
    await main._admin_request(
        "POST", "/rest/v1/manager_commercial_reports",
        body={
            "owner_user_id": actor_id,
            "report_id": report_id,
            "report_version": "1.0",
            "data_status": data_status,
            "period_start": period_start.isoformat(),
            "period_end": period_end.isoformat(),
            "filters": filters,
            "report_payload": report,
        },
    )
    await main._write_manager_audit(
        actor_id, "generate", report_id,
        f"Relatório Shopper Insights B2B gerado; status={data_status}; período={period_days} dias.",
        module="Relatórios B2B",
    )
    return report



@router.get("/api/manager/reports/shopper-insights/history")
async def manager_shopper_insights_report_history(
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    authorization: str | None = Header(default=None),
):
    """List only the authenticated owner's saved Shopper Insights report metadata."""
    import main

    owner_id = await main._verify_manager_owner(authorization)
    rows = await main._admin_request(
        "GET", "/rest/v1/manager_commercial_reports",
        params={
            "select": "report_id,report_version,data_status,period_start,period_end,filters,created_at",
            "owner_user_id": f"eq.{owner_id}",
            "order": "created_at.desc",
            "limit": str(limit),
        },
    )
    reports = rows if isinstance(rows, list) else []
    return {"reports": reports, "count": len(reports), "limit": limit}


@router.get("/api/manager/reports/shopper-insights/{report_id}")
async def manager_shopper_insights_report_detail(
    report_id: str,
    authorization: str | None = Header(default=None),
):
    """Retrieve a saved report only when it belongs to the authenticated owner."""
    import main
    from uuid import UUID
    from fastapi import HTTPException

    owner_id = await main._verify_manager_owner(authorization)
    try:
        normalized_report_id = str(UUID(report_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Identificador de relatório inválido.") from exc
    rows = await main._admin_request(
        "GET", "/rest/v1/manager_commercial_reports",
        params={
            "select": "report_id,report_version,data_status,period_start,period_end,filters,report_payload,created_at",
            "owner_user_id": f"eq.{owner_id}",
            "report_id": f"eq.{normalized_report_id}",
            "limit": "1",
        },
    )
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=404, detail="Relatório não encontrado.")
    return {"report": rows[0]["report_payload"], "metadata": {
        key: rows[0].get(key) for key in (
            "report_id", "report_version", "data_status", "period_start", "period_end", "filters", "created_at"
        )
    }}
