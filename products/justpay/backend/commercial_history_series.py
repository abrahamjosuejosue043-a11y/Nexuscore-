from datetime import datetime, timedelta, timezone
from math import isfinite

from fastapi import APIRouter, Header, Query

router = APIRouter()

_ALLOWED_STATUSES = {"available", "empty", "suppressed", "insufficient_coverage", "not_supported"}


def _safe_number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        return None
    return value


def _safe_minimum(value):
    try:
        return max(30, int(value or 30))
    except (TypeError, ValueError, OverflowError):
        return 30


def _snapshot_series_point(row):
    status = row.get("data_status")
    if status not in _ALLOWED_STATUSES:
        status = "not_supported"

    point = {
        "id": row.get("id"),
        "captured_at": row.get("captured_at"),
        "period_start": row.get("period_start"),
        "period_end": row.get("period_end"),
        "data_status": status,
        "minimum_distinct_users": _safe_minimum(row.get("minimum_distinct_users")),
        "metrics": None,
    }

    # A snapshot contributes values to a chart only when its cohort was eligible.
    if status != "available":
        return point

    indicators = row.get("indicators")
    if not isinstance(indicators, dict):
        point["data_status"] = "not_supported"
        return point

    cohort = _safe_number(indicators.get("distinct_consumers"))
    if cohort is None or cohort < point["minimum_distinct_users"]:
        point["data_status"] = "suppressed"
        return point

    events = _safe_number(indicators.get("events_analyzed"))
    stores = indicators.get("stores")
    if not isinstance(stores, list):
        stores = []

    # Sum only the allowlisted aggregate sales field. Never return store rows,
    # product names, identifiers, consumer IDs, or arbitrary snapshot JSON.
    sales_values = [
        _safe_number(store.get("aggregate_sales_total_brl"))
        for store in stores if isinstance(store, dict)
    ]
    sales_values = [value for value in sales_values if value is not None]
    metrics = {
        "distinct_consumers": int(cohort),
        "validated_purchase_events": int(events) if events is not None and events >= 0 else None,
        "aggregate_sales_total_brl": round(sum(sales_values), 2) if sales_values else None,
    }
    if all(value is None for value in metrics.values()):
        point["data_status"] = "not_supported"
        return point

    point["metrics"] = metrics
    return point


@router.get("/api/manager/commercial-history/series")
async def manager_commercial_history_series(
    period_days: int = Query(default=365, ge=7, le=3650),
    limit: int = Query(default=100, ge=1, le=500),
    authorization: str | None = Header(default=None),
):
    """Return privacy-safe, allowlisted historical points for Manager charts."""
    import main

    await main._verify_manager_owner(authorization)
    cutoff = datetime.now(timezone.utc) - timedelta(days=period_days)
    rows = await main._admin_request(
        "GET",
        "/rest/v1/manager_commercial_history",
        params={
            "select": "id,period_start,period_end,captured_at,minimum_distinct_users,data_status,indicators",
            "captured_at": "gte." + cutoff.isoformat(),
            "order": "captured_at.asc",
            "limit": str(limit),
        },
    )
    snapshots = rows if isinstance(rows, list) else []
    points = [_snapshot_series_point(row) for row in snapshots if isinstance(row, dict)]
    return {
        "points": points,
        "count": len(points),
        "period_days": period_days,
        "minimum_distinct_users": main.MINIMUM_COMMERCIAL_COHORT,
        "available_points": sum(1 for point in points if point["data_status"] == "available"),
        "message": (
            "A série contém somente apurações reais elegíveis. Pontos vazios ou suprimidos "
            "não são convertidos em valores nem interpolados."
        ),
    }
