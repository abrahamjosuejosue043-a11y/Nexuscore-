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
    store_name: Annotated[str | None, Query(min_length=2, max_length=160)] = None,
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
        and (not store_name or store_name.strip().casefold() in str(row.get("store_name") or "").casefold())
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
    if (parsed_store_id or store_name) and stores and not category:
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
        "brand": brand, "store_name": store_name, "store_id": parsed_store_id, "category": category,
    }
    report = {
        "report_metadata": {
            "report_id": report_id,
            "report_version": "2.0",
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
        "report_schema": "justpay-shopper-insights-b2b-v2",
        "basket_affinity_rules": [],
        "competitor_benchmark": [],
        "temporal_heatmap": [],
        "analytics_modules": {
            "executive_kpis": {
                "status": ("insufficient_sample" if category else "ready") if data_status == "available" else ("empty" if data_status == "empty" else "insufficient_sample"),
                "metrics": {
                    "average_ticket_brl": average_ticket,
                    "purchase_frequency_per_consumer": None,
                    "items_per_basket": None,
                    "period_comparison": None,
                    "demographic_distribution": None
                },
                "coverage": {"distinct_consumers": distinct_consumers, "minimum_distinct_consumers": main.MINIMUM_COMMERCIAL_COHORT}
            },
            "product_performance": {
                "status": "insufficient_sample" if products else ("empty" if data_status == "empty" else "insufficient_sample"),
                "metrics": {"products": []},
                "coverage": {"minimum_distinct_consumers": main.MINIMUM_COMMERCIAL_COHORT, "minimum_transactions": 50,
                             "transaction_count_available": False}
            },
            "basket_affinity": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                "metrics": {"rules": []}, "coverage": {"minimum_distinct_consumers": 30}},
            "share_of_wallet": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                "metrics": {"target_share": None, "competitor_shares": []},
                                "coverage": {"multi_retailer_panel_available": False}},
            "price_elasticity": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                 "metrics": {"promotional_volume_share": None, "elasticity": None},
                                 "coverage": {"observed_paid_prices_available": False}},
            "promotion_cannibalization": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                          "metrics": {"brand_effects": []},
                                          "coverage": {"promotion_and_subcategory_history_available": False}},
            "temporal_heatmap": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                 "metrics": {"weekday_hour_blocks": [], "shopping_missions": []},
                                 "coverage": {"timestamp_granularity_available": False}},
            "churn_and_migration": {"status": "empty" if data_status == "empty" else "insufficient_sample",
                                    "metrics": {"churn_rate": None, "migration_categories": []},
                                    "coverage": {"consumer_level_multi_retailer_history_available": False}}
        },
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
            "executive_kpis": ("ready" if data_status == "available" and not category else ("insufficient_sample" if data_status == "available" else ("empty" if data_status == "empty" else "insufficient_sample"))),
            "product_performance": ("insufficient_sample" if data_status == "available" else ("empty" if data_status == "empty" else "insufficient_sample")),
            "basket_affinity": "empty" if data_status == "empty" else "insufficient_sample",
            "share_of_wallet": "empty" if data_status == "empty" else "insufficient_sample",
            "price_elasticity": "empty" if data_status == "empty" else "insufficient_sample",
            "promotion_cannibalization": "empty" if data_status == "empty" else "insufficient_sample",
            "temporal_heatmap": "empty" if data_status == "empty" else "insufficient_sample",
            "churn_and_migration": "empty" if data_status == "empty" else "insufficient_sample",
        },
        "methodology": {
            "validated_purchases_only": True,
            "consent_required": True,
            "minimum_distinct_consumers": main.MINIMUM_COMMERCIAL_COHORT,
            "small_cohorts_suppressed": True,
            "sales_total_scope": "Soma dos supermercados incluídos que atendem à coorte mínima; não inclui lojas suprimidas.",
            "average_ticket_formula": "Vendas agregadas incluídas / compras validadas incluídas.",
            "v2_status_contract": ["ready", "insufficient_sample", "empty"],
            "product_coverage_rule": "N >= 30 consumidores distintos e M >= 50 transações; M ainda não é retornado pela fonte agregada atual, portanto o módulo permanece insuficiente.",
            "limitations": [
                "Módulos que exigem linhas NFC-e detalhadas, preços pagos, histórico multi-varejista ou dados demográficos permanecem insuficientes até a ingestão e validação desses campos.",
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
            "report_version": "2.0",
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
    await main._write_manager_audit(
        owner_id, "view", normalized_report_id,
        "Relatório Shopper Insights B2B consultado.",
        module="Relatórios B2B",
    )
    return {"report": rows[0]["report_payload"], "metadata": {
        key: rows[0].get(key) for key in (
            "report_id", "report_version", "data_status", "period_start", "period_end", "filters", "created_at"
        )
    }}


@router.get("/api/manager/reports/shopper-insights/{report_id}/pdf")
async def manager_shopper_insights_report_pdf(
    report_id: str,
    authorization: str | None = Header(default=None),
):
    """Render an owner-scoped saved Shopper Insights report as a PDF document."""
    import main
    from io import BytesIO
    from uuid import UUID
    from xml.sax.saxutils import escape
    from fastapi import HTTPException
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    owner_id = await main._verify_manager_owner(authorization)
    try:
        normalized_report_id = str(UUID(report_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Identificador de relatório inválido.") from exc

    rows = await main._admin_request(
        "GET", "/rest/v1/manager_commercial_reports",
        params={
            "select": "report_id,report_payload",
            "owner_user_id": f"eq.{owner_id}",
            "report_id": f"eq.{normalized_report_id}",
            "limit": "1",
        },
    )
    if not isinstance(rows, list) or not rows or not isinstance(rows[0].get("report_payload"), dict):
        raise HTTPException(status_code=404, detail="Relatório não encontrado.")

    report = rows[0]["report_payload"]
    metadata = report.get("report_metadata") if isinstance(report.get("report_metadata"), dict) else {}
    kpis = report.get("executive_kpis") if isinstance(report.get("executive_kpis"), dict) else {}
    methodology = report.get("methodology") if isinstance(report.get("methodology"), dict) else {}
    module_status = report.get("module_status") if isinstance(report.get("module_status"), dict) else {}

    def safe(value):
        return escape(str(value if value is not None else "—"))

    def brl(value):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return "—"
        return ("R$ " + f"{value:,.2f}").replace(",", "X").replace(".", ",").replace("X", ".")

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm,
        topMargin=18 * mm, bottomMargin=18 * mm,
        title="JustPay Shopper Insights B2B",
        author="JustPay Manager",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="JPTitle", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=19, leading=23, alignment=TA_LEFT, textColor=colors.HexColor("#153e5c"),
        spaceAfter=5 * mm,
    ))
    styles.add(ParagraphStyle(
        name="JPSection", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=12, leading=15, textColor=colors.HexColor("#153e5c"),
        spaceBefore=5 * mm, spaceAfter=2 * mm,
    ))
    styles.add(ParagraphStyle(
        name="JPBody", parent=styles["BodyText"], fontName="Helvetica",
        fontSize=8.5, leading=12, textColor=colors.HexColor("#334b5b"),
    ))
    story = [
        Paragraph("JUSTPAY MANAGER", styles["JPBody"]),
        Paragraph("Shopper Insights B2B", styles["JPTitle"]),
        Paragraph(
            f"Relatório: {safe(metadata.get('report_id'))} · Versão {safe(metadata.get('report_version', '1.0'))}",
            styles["JPBody"],
        ),
        Paragraph(
            f"Período: {safe(metadata.get('period'))} · Gerado em: {safe(metadata.get('generated_at'))}",
            styles["JPBody"],
        ),
        Paragraph(
            f"Estado dos dados: {safe(metadata.get('data_status'))} · Coorte mínima: "
            f"{safe(metadata.get('minimum_distinct_users', 30))} consumidores",
            styles["JPBody"],
        ),
        Spacer(1, 4 * mm),
    ]

    filters = metadata.get("filters") if isinstance(metadata.get("filters"), dict) else {}
    filter_text = " · ".join(
        f"{label}: {safe(filters.get(key))}" for key, label in (
            ("state", "UF"), ("region", "Região"), ("city", "Cidade"),
            ("brand", "Bandeira"), ("store_id", "Unidade"), ("category", "Categoria"),
        ) if filters.get(key)
    )
    if filter_text:
        story.append(Paragraph(f"Filtros: {filter_text}", styles["JPBody"]))

    story.append(Paragraph("Indicadores executivos", styles["JPSection"]))
    kpi_rows = [
        ["Indicador", "Resultado"],
        ["Ticket médio", brl(kpis.get("average_ticket_brl"))],
        ["Compras validadas incluídas", safe(kpis.get("validated_purchase_events"))],
        ["Vendas agregadas incluídas", brl(kpis.get("aggregate_sales_total_brl"))],
        ["Supermercados incluídos", safe(kpis.get("stores_included"))],
        ["Consumidores distintos no recorte", safe(kpis.get("distinct_consumers"))],
    ]
    kpi_table = Table(kpi_rows, colWidths=[105 * mm, 55 * mm], repeatRows=1)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#153e5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d7e1e7")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f7f9")]),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(kpi_table)

    products = report.get("product_performance") if isinstance(report.get("product_performance"), list) else []
    story.append(Paragraph("Desempenho de produtos", styles["JPSection"]))
    if products:
        product_rows = [["Produto", "Categoria", "Consumidores", "Preço médio"]]
        for item in products[:50]:
            if not isinstance(item, dict):
                continue
            product_rows.append([
                Paragraph(safe(item.get("product")), styles["JPBody"]),
                Paragraph(safe(item.get("category")), styles["JPBody"]),
                safe(item.get("distinct_consumers")),
                brl(item.get("average_unit_price_brl")),
            ])
        product_table = Table(product_rows, colWidths=[55 * mm, 45 * mm, 30 * mm, 30 * mm], repeatRows=1)
        product_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#153e5c")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d7e1e7")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f7f9")]),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(product_table)
    else:
        story.append(Paragraph("Não há produtos com cobertura suficiente para este recorte.", styles["JPBody"]))

    story.append(Paragraph("Inteligência comercial — contrato v2.0", styles["JPSection"]))
    module_rows = [["Módulo", "Estado"]]
    module_labels = {
        "executive_kpis": "Indicadores executivos",
        "product_performance": "Desempenho de produtos",
        "basket_affinity": "Afinidade de cesta",
        "share_of_wallet": "Share of Wallet",
        "price_elasticity": "Elasticidade de preço",
        "promotion_cannibalization": "Canibalização promocional",
        "temporal_heatmap": "Mapa temporal",
        "churn_and_migration": "Churn e migração",
    }
    for key, label in module_labels.items():
        module_rows.append([label, safe(module_status.get(key, "insufficient_sample"))])
    module_table = Table(module_rows, colWidths=[105 * mm, 55 * mm], repeatRows=1)
    module_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#153e5c")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d7e1e7")),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(module_table)

    story.append(Paragraph("Metodologia e limitações", styles["JPSection"]))
    story.append(Paragraph(
        "Somente compras validadas e consentidas alimentam a análise. Grupos com menos de "
        f"{safe(methodology.get('minimum_distinct_consumers', 30))} consumidores distintos são suprimidos. "
        "Consumidores não são somados entre supermercados quando isso poderia causar dupla contagem.",
        styles["JPBody"],
    ))
    for note in methodology.get("limitations", []) if isinstance(methodology.get("limitations"), list) else []:
        story.append(Paragraph("- " + safe(note), styles["JPBody"]))
        story.append(Spacer(1, 1.5 * mm))

    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        "Documento interno do JustPay Manager. O compartilhamento comercial exige autorização, "
        "finalidade definida e revisão de privacidade/LGPD. Dados ausentes ou suprimidos não são estimados.",
        styles["JPBody"],
    ))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#71818c"))
        canvas.drawString(18 * mm, 10 * mm, "JustPay Manager · Shopper Insights B2B")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Página {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    pdf = buffer.getvalue()
    await main._write_manager_audit(
        owner_id, "export_pdf", normalized_report_id,
        "Relatório Shopper Insights B2B exportado em PDF.",
        module="Relatórios B2B",
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="justpay-shopper-insights-{normalized_report_id}.pdf"'},
    )



@router.get("/api/manager/reports/shopper-insights/{report_id}/json")
async def manager_shopper_insights_report_json(
    report_id: str,
    authorization: str | None = Header(default=None),
):
    """Export a saved report as JSON and record the export in the audit trail."""
    import main
    from uuid import UUID
    from fastapi import HTTPException
    from fastapi.responses import JSONResponse

    owner_id = await main._verify_manager_owner(authorization)
    try:
        normalized_report_id = str(UUID(report_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Identificador de relatório inválido.") from exc
    rows = await main._admin_request(
        "GET", "/rest/v1/manager_commercial_reports",
        params={
            "select": "report_payload",
            "owner_user_id": f"eq.{owner_id}",
            "report_id": f"eq.{normalized_report_id}",
            "limit": "1",
        },
    )
    if not isinstance(rows, list) or not rows or not isinstance(rows[0].get("report_payload"), dict):
        raise HTTPException(status_code=404, detail="Relatório não encontrado.")
    await main._write_manager_audit(
        owner_id, "export_json", normalized_report_id,
        "Relatório Shopper Insights B2B exportado em JSON.",
        module="Relatórios B2B",
    )
    return JSONResponse(content=rows[0]["report_payload"])
