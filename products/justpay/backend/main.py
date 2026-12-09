from fastapi import FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Literal
import httpx
import hashlib
import logging
import math
import os
from datetime import datetime, timezone
import re
import unicodedata
from difflib import SequenceMatcher
from html.parser import HTMLParser
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit, parse_qs

from ai_gateway import assistant_reply, _verify_manager_owner

app = FastAPI(
    title="JustPay AI API",
    version="0.1.0",
    description="Private AI gateway for JustPay consumer and Manager applications.",
)

# Static /series route must precede the dynamic /{snapshot_id} route.
from commercial_history_series import router as commercial_history_series_router
app.include_router(commercial_history_series_router)
from commercial_history_integrity import router as commercial_history_integrity_router
app.include_router(commercial_history_integrity_router)

# Register static history-series route before the dynamic /{snapshot_id} route below.

origins = [v.strip() for v in os.getenv("CORS_ORIGINS", "").split(",") if v.strip()]
# Explicitly allow the packaged Android WebView and the consumer web app.
for origin in ("https://appassets.androidplatform.net", "https://justpay-ai-consumer-web.onrender.com"):
    if origin not in origins:
        origins.append(origin)
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Cache-Control"],
)

MINIMUM_COMMERCIAL_COHORT = 30

def _has_minimum_commercial_cohort(result: dict) -> bool:
    distinct_users = result.get("distinct_consumers") if isinstance(result, dict) else None
    return isinstance(distinct_users, int) and not isinstance(distinct_users, bool) and distinct_users >= MINIMUM_COMMERCIAL_COHORT

class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    images: list[str] = Field(default_factory=list, max_length=2)
    task: str = Field(default="shopping_assistant", max_length=40)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "justpay-ai", "version": app.version}

@app.post("/api/ai/assistant")
async def ai_assistant(payload: AssistantRequest, authorization: str | None = Header(default=None)):
    return await assistant_reply(
        message=payload.message,
        images=payload.images,
        task=payload.task,
        authorization=authorization,
    )

class ManagerCopilotRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str = Field(min_length=36, max_length=36)

@app.get("/api/manager/metrics")
async def manager_metrics(authorization: str | None = Header(default=None)):
    """Owner-only read access to aggregate Manager KPI snapshots."""
    from ai_gateway import manager_metrics_reply
    return await manager_metrics_reply(authorization=authorization)

@app.post("/api/manager/copilot")
async def manager_copilot(payload: ManagerCopilotRequest, authorization: str | None = Header(default=None)):
    """Private administrative copilot; backend verifies owner membership."""
    from ai_gateway import manager_copilot_reply
    return await manager_copilot_reply(message=payload.message, authorization=authorization, conversation_id=payload.conversation_id)



@app.get("/api/manager/copilot/history")
async def manager_copilot_history(conversation_id: str = Query(..., min_length=36, max_length=36), authorization: str | None = Header(default=None)):
    """Retrieve the authenticated owner's persisted Copilot conversation."""
    from ai_gateway import _verify_manager_owner, _copilot_db_request
    user_id = await _verify_manager_owner(authorization)
    if not re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", conversation_id):
        raise HTTPException(status_code=422, detail="Identificador de conversa inválido.")
    rows = await _copilot_db_request("GET", params={
        "select": "role,content,provider,model,created_at",
        "owner_user_id": f"eq.{user_id}", "conversation_id": f"eq.{conversation_id}",
        "order": "created_at.asc", "limit": "40"
    })
    return {"messages": rows, "count": len(rows)}

@app.get("/api/manager/stores/map")
async def manager_stores_map(authorization: str | None = Header(default=None), response: Response = None):
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    """Return verified active store locations to authorized Manager owners only."""
    await _verify_manager_owner(authorization)
    rows = await _admin_request(
        "GET",
        "/rest/v1/justpay_stores",
        params={
            "select": "id,name,brand,address,city,state,latitude,longitude,updated_at",
            "active": "eq.true",
            "verification_status": "eq.verified",
            "order": "name.asc",
            "limit": "1000",
        },
    )
    verified = rows if isinstance(rows, list) else []
    mapped = [
        store for store in verified
        if store.get("latitude") is not None and store.get("longitude") is not None
    ]
    return {
        "stores": mapped,
        "summary": {
            "verified": len(verified),
            "mapped": len(mapped),
            "without_coordinates": len(verified) - len(mapped),
        },
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }



@app.get("/api/manager/intelligence/geography")
async def manager_intelligence_geography(
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Return Brazil's regional hierarchy and only real active, verified store coverage."""
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    await _verify_manager_owner(authorization)

    state_regions = {
        "AC": ("Acre", "Norte"), "AP": ("Amapá", "Norte"), "AM": ("Amazonas", "Norte"),
        "PA": ("Pará", "Norte"), "RO": ("Rondônia", "Norte"), "RR": ("Roraima", "Norte"),
        "TO": ("Tocantins", "Norte"),
        "AL": ("Alagoas", "Nordeste"), "BA": ("Bahia", "Nordeste"),
        "CE": ("Ceará", "Nordeste"), "MA": ("Maranhão", "Nordeste"),
        "PB": ("Paraíba", "Nordeste"), "PE": ("Pernambuco", "Nordeste"),
        "PI": ("Piauí", "Nordeste"), "RN": ("Rio Grande do Norte", "Nordeste"),
        "SE": ("Sergipe", "Nordeste"),
        "DF": ("Distrito Federal", "Centro-Oeste"), "GO": ("Goiás", "Centro-Oeste"),
        "MT": ("Mato Grosso", "Centro-Oeste"), "MS": ("Mato Grosso do Sul", "Centro-Oeste"),
        "ES": ("Espírito Santo", "Sudeste"), "MG": ("Minas Gerais", "Sudeste"),
        "RJ": ("Rio de Janeiro", "Sudeste"), "SP": ("São Paulo", "Sudeste"),
        "PR": ("Paraná", "Sul"), "RS": ("Rio Grande do Sul", "Sul"),
        "SC": ("Santa Catarina", "Sul"),
    }
    rows = await _admin_request(
        "GET",
        "/rest/v1/justpay_stores",
        params={
            "select": "state,city,brand",
            "active": "eq.true",
            "verification_status": "eq.verified",
            "limit": "5000",
        },
    )
    verified = rows if isinstance(rows, list) else []
    state_counts: dict[str, int] = {}
    city_counts: dict[tuple[str, str], int] = {}
    brands = set()
    for row in verified:
        code = str(row.get("state") or "").strip().upper()
        city = str(row.get("city") or "").strip()
        brand = str(row.get("brand") or "").strip()
        if code in state_regions:
            state_counts[code] = state_counts.get(code, 0) + 1
            if city:
                key = (code, city)
                city_counts[key] = city_counts.get(key, 0) + 1
        if brand:
            brands.add(brand)

    states = [
        {"code": code, "name": name, "region": region, "verified_stores": state_counts.get(code, 0)}
        for code, (name, region) in sorted(state_regions.items(), key=lambda item: item[1][0])
    ]
    cities = [
        {"state": code, "name": city, "verified_stores": count}
        for (code, city), count in sorted(city_counts.items(), key=lambda item: (item[0][0], item[0][1].casefold()))
    ]
    region_summary = [
        {"name": region, "states": sum(1 for _, (_, state_region) in state_regions.items() if state_region == region),
         "verified_stores": sum(count for code, count in state_counts.items() if state_regions[code][1] == region)}
        for region in ("Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul")
    ]
    return {
        "regions": region_summary,
        "states": states,
        "cities": cities,
        "brands": sorted(brands, key=str.casefold),
        "verified_store_count": len(verified),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/manager/commercial-history/snapshots")
async def manager_create_commercial_snapshot(
    period_days: int = Query(default=90, ge=7, le=365),
    authorization: str | None = Header(default=None),
):
    """Persist a privacy-safe aggregate snapshot for historical trend analysis."""
    actor_id = await _verify_manager_owner(authorization)
    period_end = datetime.now(timezone.utc)
    period_start = period_end - timedelta(days=period_days)
    result = await _admin_request(
        "POST",
        "/rest/v1/rpc/justpay_manager_commercial_intelligence",
        body={
            "p_minimum_users": MINIMUM_COMMERCIAL_COHORT,
            "p_period_start": period_start.isoformat(),
            "p_period_end": period_end.isoformat(),
        },
    )
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida ao gerar histórico comercial.")
    status = result.get("data_status", "empty")
    if status not in {"available", "suppressed", "empty"}:
        status = "empty"
    if status == "available" and not _has_minimum_commercial_cohort(result):
        status = "suppressed"
    if status != "available":
        return {
            "status": "waiting_for_consumer_data" if status == "empty" else "insufficient_anonymous_cohort",
            "data_status": status,
            "saved": False,
            "message": (
                "O histórico será iniciado quando o JustPay.AI enviar compras validadas "
                "com consentimento ativo e amostra agregada suficiente."
                if status == "empty"
                else "A amostra ainda não atingiu o mínimo de 30 consumidores distintos; nenhum histórico foi gravado."
            ),
        }
    payload = {
        "period_start": result.get("period_start", period_start.isoformat()),
        "period_end": result.get("period_end", period_end.isoformat()),
        "stores": result.get("stores", []) if isinstance(result.get("stores"), list) else [],
        "regions": result.get("regions", []) if isinstance(result.get("regions"), list) else [],
        "cities": result.get("cities", []) if isinstance(result.get("cities"), list) else [],
        "city_brands": result.get("city_brands", []) if isinstance(result.get("city_brands"), list) else [],
        "products": result.get("products", []) if isinstance(result.get("products"), list) else [],
        "distinct_consumers": result.get("distinct_consumers"),
        "events_analyzed": result.get("events_analyzed"),
        "minimum_distinct_users": MINIMUM_COMMERCIAL_COHORT,
        "data_status": status,
        "message": result.get("message", "Indicadores agregados do período."),
    }
    from commercial_history_integrity import snapshot_integrity_issues
    integrity_issues = snapshot_integrity_issues({
        "period_start": payload["period_start"],
        "period_end": payload["period_end"],
        "minimum_distinct_users": MINIMUM_COMMERCIAL_COHORT,
        "data_status": status,
        "indicators": payload,
    })
    if integrity_issues:
        raise HTTPException(
            status_code=502,
            detail="A apuração foi bloqueada por falha de integridade: " + ", ".join(integrity_issues[:5]),
        )
    rows = await _admin_request(
        "POST",
        "/rest/v1/manager_commercial_history",
        body={
            "period_start": payload["period_start"],
            "period_end": payload["period_end"],
            "minimum_distinct_users": MINIMUM_COMMERCIAL_COHORT,
            "data_status": status,
            "indicators": payload,
            "created_by": actor_id,
        },
    )
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=502, detail="O snapshot histórico não foi confirmado no banco.")
    row = rows[0]
    return {
        "status": "saved",
        "snapshot": {
            "id": row.get("id"),
            "period_start": row.get("period_start"),
            "period_end": row.get("period_end"),
            "captured_at": row.get("captured_at"),
            "data_status": row.get("data_status"),
            "minimum_distinct_users": row.get("minimum_distinct_users"),
        },
    }


@app.get("/api/manager/commercial-history")
async def manager_list_commercial_history(
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
    captured_from: str | None = Query(default=None, max_length=10),
    captured_to: str | None = Query(default=None, max_length=10),
    data_status: Literal["available", "suppressed", "empty"] | None = Query(default=None),
    authorization: str | None = Header(default=None),
):
    """List filtered snapshot metadata only; detailed aggregate payloads are fetched separately."""
    await _verify_manager_owner(authorization)

    params = {
        "select": "id,period_start,period_end,captured_at,minimum_distinct_users,data_status",
        "order": "captured_at.desc",
        "limit": str(limit),
        "offset": str(offset),
    }
    date_filters = []
    for value, operator, boundary in (
        (captured_from, "gte", "T00:00:00+00:00"),
        (captured_to, "lte", "T23:59:59.999999+00:00"),
    ):
        if value:
            try:
                parsed = datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="Informe datas no formato AAAA-MM-DD.") from exc
            date_filters.append(f"captured_at.{operator}.{parsed.isoformat()}{boundary}")
    if captured_from and captured_to and captured_from > captured_to:
        raise HTTPException(status_code=422, detail="A data inicial não pode ser posterior à data final.")
    if date_filters:
        params["and"] = "(" + ",".join(date_filters) + ")"
    if data_status:
        params["data_status"] = f"eq.{data_status}"

    rows = await _admin_request("GET", "/rest/v1/manager_commercial_history", params=params)
    return {
        "snapshots": rows if isinstance(rows, list) else [],
        "count": len(rows) if isinstance(rows, list) else 0,
        "limit": limit,
        "offset": offset,
        "filters": {"captured_from": captured_from, "captured_to": captured_to, "data_status": data_status},
    }


@app.get("/api/manager/commercial-history/{snapshot_id}")
async def manager_get_commercial_snapshot(
    snapshot_id: str,
    authorization: str | None = Header(default=None),
):
    """Retrieve one previously captured aggregate snapshot."""
    await _verify_manager_owner(authorization)
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", snapshot_id):
        raise HTTPException(status_code=422, detail="Identificador de histórico inválido.")
    rows = await _admin_request(
        "GET",
        "/rest/v1/manager_commercial_history",
        params={
            "select": "id,period_start,period_end,captured_at,minimum_distinct_users,data_status,indicators",
            "id": f"eq.{snapshot_id}",
            "limit": "1",
        },
    )
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=404, detail="Registro histórico não encontrado.")
    row = rows[0]
    return {"snapshot": row}


@app.get("/api/manager/map/indicators")
async def manager_map_indicators(
    period_days: int = Query(default=90, ge=7, le=365),
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    """Owner-only commercial indicators; database function enforces minimum cohort suppression."""
    await _verify_manager_owner(authorization)
    period_end = datetime.now(timezone.utc)
    period_start = period_end - timedelta(days=period_days)
    result = await _admin_request(
        "POST",
        "/rest/v1/rpc/justpay_manager_commercial_intelligence",
        body={
            "p_minimum_users": MINIMUM_COMMERCIAL_COHORT,
            "p_period_start": period_start.isoformat(),
            "p_period_end": period_end.isoformat(),
        },
    )
    if isinstance(result, list) and result:
        result = result[0]
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida dos indicadores comerciais.")
    data_status = result.get("data_status", "empty")
    if data_status not in {"available", "suppressed", "empty"}:
        data_status = "empty"
    if data_status == "available" and not _has_minimum_commercial_cohort(result):
        data_status = "suppressed"
    expose_indicators = data_status == "available"
    return {
        "stores": result.get("stores", []) if expose_indicators and isinstance(result.get("stores"), list) else [],
        "regions": result.get("regions", []) if expose_indicators and isinstance(result.get("regions"), list) else [],
        "products": result.get("products", []) if expose_indicators and isinstance(result.get("products"), list) else [],
        "distinct_consumers": result.get("distinct_consumers") if expose_indicators else None,
        "events_analyzed": result.get("events_analyzed") if expose_indicators else None,
        "minimum_distinct_users": result.get("minimum_distinct_users", MINIMUM_COMMERCIAL_COHORT),
        "period_start": result.get("period_start", period_start.isoformat()),
        "period_end": result.get("period_end", period_end.isoformat()),
        "data_status": data_status,
        "message": result.get("message", "Sem indicadores comerciais disponíveis."),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


def _admin_config():
    base = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    secret = os.getenv("SUPABASE_SECRET_KEY", "").strip().strip('"').strip("'")
    if not base or not secret:
        raise HTTPException(status_code=503, detail="Gestão administrativa não configurada no servidor.")
    return base, {"apikey": secret, "Authorization": f"Bearer {secret}"}


async def _admin_request(method: str, path: str, *, params=None, body=None):
    base, headers = _admin_config()
    if body is not None:
        headers = {**headers, "Content-Type": "application/json", "Prefer": "return=representation"}
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.request(method, f"{base}{path}", params=params, json=body, headers=headers)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=503, detail="Serviço administrativo do Supabase indisponível.") from exc
    if response.status_code >= 400:
        detail = "Operação administrativa não concluída."
        try:
            payload = response.json()
            detail = str(payload.get("msg") or payload.get("message") or payload.get("error_description") or detail)
        except (ValueError, AttributeError):
            pass
        raise HTTPException(status_code=409 if response.status_code in (400, 409, 422) else 502, detail=detail[:240])
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise HTTPException(status_code=502, detail="Resposta inválida do serviço administrativo.") from exc


async def _write_manager_audit(actor_id: str, action: str, record_id: str | None, summary: str, module: str = "Equipe e permissões"):
    await _admin_request(
        "POST",
        "/rest/v1/manager_audit_logs",
        body={"actor_id": actor_id, "action": action, "module": module, "record_id": record_id, "summary": summary},
    )


class ManagerInviteRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    name: str = Field(default="", max_length=100)


class ManagerMemberUpdate(BaseModel):
    active: bool


@app.get("/api/manager/team")
async def manager_team(authorization: str | None = Header(default=None)):
    """List Manager memberships and matching Auth user identities for active owners."""
    await _verify_manager_owner(authorization)
    memberships = await _admin_request(
        "GET", "/rest/v1/manager_memberships",
        params={"select": "auth_user_id,role,active,created_at,updated_at", "order": "created_at.asc"},
    )
    users_payload = await _admin_request("GET", "/auth/v1/admin/users", params={"page": "1", "per_page": "100"})
    users = users_payload.get("users", []) if isinstance(users_payload, dict) else []
    by_id = {str(user.get("id")): user for user in users if isinstance(user, dict)}
    result = []
    for member in memberships if isinstance(memberships, list) else []:
        user = by_id.get(str(member.get("auth_user_id")), {})
        result.append({
            **member,
            "email": user.get("email", ""),
            "last_sign_in_at": user.get("last_sign_in_at"),
            "invited_at": user.get("invited_at"),
        })
    return {"members": result, "count": len(result)}


@app.post("/api/manager/team/invite")
async def manager_invite(payload: ManagerInviteRequest, authorization: str | None = Header(default=None)):
    actor_id = await _verify_manager_owner(authorization)
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise HTTPException(status_code=422, detail="Informe um e-mail válido.")
    invitation = await _admin_request(
        "POST", "/auth/v1/invite",
        body={"email": email, "data": {"name": payload.name.strip()[:100]}},
    )
    invited_user = invitation.get("user", invitation) if isinstance(invitation, dict) else {}
    user_id = str(invited_user.get("id") or "")
    if not user_id:
        raise HTTPException(status_code=502, detail="O convite foi processado, mas o identificador do usuário não foi retornado. Verifique Auth > Users antes de reenviar.")
    existing = await _admin_request(
        "GET", "/rest/v1/manager_memberships",
        params={"select": "auth_user_id", "auth_user_id": f"eq.{user_id}"},
    )
    if existing:
        raise HTTPException(status_code=409, detail="Este usuário já possui vínculo com o Manager.")
    await _admin_request(
        "POST", "/rest/v1/manager_memberships",
        body={"auth_user_id": user_id, "role": "team", "active": True},
    )
    await _write_manager_audit(actor_id, "invite", user_id, f"Convite enviado para membro da equipe: {email}")
    return {"status": "invited", "user_id": user_id, "email": email, "role": "team"}


@app.patch("/api/manager/team/{user_id}")
async def manager_update_member(user_id: str, payload: ManagerMemberUpdate, authorization: str | None = Header(default=None)):
    actor_id = await _verify_manager_owner(authorization)
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", user_id):
        raise HTTPException(status_code=422, detail="Identificador de usuário inválido.")
    if user_id == actor_id and not payload.active:
        raise HTTPException(status_code=409, detail="O proprietário não pode desativar o próprio acesso.")
    target_rows = await _admin_request(
        "GET", "/rest/v1/manager_memberships",
        params={"select": "auth_user_id,role,active", "auth_user_id": f"eq.{user_id}"},
    )
    if not target_rows:
        raise HTTPException(status_code=404, detail="Membro não encontrado.")
    target = target_rows[0]
    if target.get("role") == "owner":
        raise HTTPException(status_code=403, detail="A função de proprietário não pode ser alterada por esta tela.")
    if not payload.active and target.get("active") is True:
        # The endpoint never changes owner records; this guard also protects against an inconsistent membership table.
        owners = await _admin_request(
            "GET", "/rest/v1/manager_memberships",
            params={"select": "auth_user_id", "role": "eq.owner", "active": "eq.true"},
        )
        if not owners:
            raise HTTPException(status_code=409, detail="A operação deixaria o Manager sem proprietário ativo.")
    await _admin_request(
        "PATCH", "/rest/v1/manager_memberships",
        params={"auth_user_id": f"eq.{user_id}", "role": "eq.team"},
        body={"active": payload.active},
    )
    await _write_manager_audit(actor_id, "activate" if payload.active else "deactivate", user_id,
                               "Acesso de membro da equipe ativado." if payload.active else "Acesso de membro da equipe desativado.")
    return {"status": "updated", "user_id": user_id, "active": payload.active, "role": "team"}


# Consumer data ingestion and privacy-aware commercial intelligence.
from datetime import datetime, timedelta, timezone
from typing import Literal
from ai_gateway import _verify_supabase_user


class ConsumerConsentRequest(BaseModel):
    consent_version: str = Field(min_length=1, max_length=40)
    aggregate_analytics: bool = False
    detailed_analytics: bool = False
    location_while_using: bool = False

class ConsumerLocationRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_m: float | None = Field(default=None, ge=0, le=100000)


class ConsumerProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=254)
    alert_limit: float | None = Field(default=None, ge=0.01, le=1000000)
    shopping_list: list[dict] | None = Field(default=None, max_length=200)
    cart: list[dict] | None = Field(default=None, max_length=200)
    latest_proof: dict | None = None


class PurchaseItemInput(BaseModel):
    product_id: str | None = Field(default=None, max_length=36)
    product_name: str = Field(min_length=1, max_length=160)
    category: str = Field(default="Geral", max_length=80)
    quantity: float = Field(gt=0, le=100000)
    unit: str = Field(default="un", max_length=20)
    unit_price: float = Field(ge=0, le=100000000)
    line_total: float = Field(ge=0, le=100000000)


class ConsumerPurchaseRequest(BaseModel):
    store_id: str | None = Field(default=None, max_length=36)
    occurred_at: datetime
    source: Literal["receipt", "manual", "barcode"]
    total_amount: float | None = Field(default=None, ge=0, le=100000000)
    receipt_fingerprint: str | None = Field(default=None, max_length=128)
    items: list[PurchaseItemInput] = Field(min_length=1, max_length=100)
    # Coordinates are transient inputs used only while the app is open; never persisted.
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)



class ShelfReceiptItem(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    price: float = Field(gt=0, le=100000000)
    quantity: float = Field(default=1, gt=0, le=100000)
    unit: str = Field(default="un", max_length=20)
    captured_at: str | None = Field(default=None, max_length=40)
    label_photo: str | None = Field(default=None, max_length=300000)


class ConsumerReceiptImportRequest(BaseModel):
    qr_payload: str = Field(min_length=10, max_length=4096)
    official_page_html: str | None = Field(default=None, max_length=1500000)
    official_page_text: str | None = Field(default=None, max_length=500000)
    official_page_url: str | None = Field(default=None, max_length=4096)
    shelf_items: list[ShelfReceiptItem] = Field(default_factory=list, max_length=100)


class ConsumerReceiptImageOCRRequest(BaseModel):
    receipt_image: str = Field(min_length=100, max_length=5500000)


class ConsumerReceiptImageCompareRequest(BaseModel):
    audit_id: str = Field(min_length=36, max_length=36)
    shelf_items: list[ShelfReceiptItem] = Field(default_factory=list, max_length=100)


class _NfceHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self.current_row = None
        self.current_cell = None
        self.all_text = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self.current_row = []
        elif tag in ("td", "th") and self.current_row is not None:
            self.current_cell = []

    def handle_data(self, data):
        value = data.strip()
        if not value:
            return
        self.all_text.append(value)
        if self.current_cell is not None:
            self.current_cell.append(value)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("td", "th") and self.current_cell is not None:
            self.current_row.append(" ".join(self.current_cell).strip())
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            if self.current_row:
                self.rows.append(self.current_row)
            self.current_row = None
            self.current_cell = None


def _nfce_valid_access_key(key: str) -> bool:
    if not re.fullmatch(r"\d{44}", key or ""):
        return False
    if key[:2] not in {"11","12","13","14","15","16","17","21","22","23","24","25","26","27","28","29","31","32","33","35","41","42","43","50","51","52","53"}:
        return False
    if key[20:22] not in {"65", "59"}:
        return False
    weights = (2, 3, 4, 5, 6, 7, 8, 9)
    total = sum(int(digit) * weights[index % 8] for index, digit in enumerate(reversed(key[:43])))
    remainder = total % 11
    check_digit = 0 if remainder < 2 else 11 - remainder
    return check_digit == int(key[43])


def _nfce_host_and_key(qr_payload: str):
    try:
        parsed = urlsplit(qr_payload.strip())
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme.lower() != "https" or not host.endswith(".gov.br") or parsed.username or parsed.password:
            raise ValueError
        if parsed.port not in (None, 443) or not any(token in host for token in ("nfce", "fazenda", "sefaz", "svrs", "nfe", "dfe")):
            raise ValueError
        query = parse_qs(parsed.query)
        candidates = []
        for key in ("p", "chNFe", "chave", "chaveAcesso"):
            candidates.extend(query.get(key, []))
        candidates.append(parsed.path)
        access_key = ""
        for candidate in candidates:
            match = re.search(r"(?<!\d)(\d{44})(?!\d)", str(candidate))
            if match:
                access_key = match.group(1)
                break
        if not access_key or not _nfce_valid_access_key(access_key):
            raise ValueError
        return parsed, host, access_key
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="QR Code inválido: não foi possível validar o endereço oficial e a chave de acesso da NFC-e.")


def _nfce_decimal(value: str):
    raw = re.sub(r"[^0-9,.-]", "", str(value or "")).strip()
    if not raw:
        return None
    if "," in raw:
        raw = raw.replace(".", "").replace(",", ".")
    try:
        number = float(raw)
        return number if number >= 0 and number < 100000000 else None
    except ValueError:
        return None


def _nfce_parse_items(html: str):
    content = html[:2_000_000]
    if content.lstrip().startswith("<?xml") or re.search(r"<(?:nfeProc|NFe|infNFe)(?:\s|>)", content[:500], re.I):
        try:
            root = ET.fromstring(content)
            def local_name(node):
                return node.tag.rsplit("}", 1)[-1]
            def child_text(node, wanted):
                return next((child.text.strip() for child in node.iter()
                             if local_name(child) == wanted and child.text and child.text.strip()), None)
            items = []
            for detail in (node for node in root.iter() if local_name(node) == "det"):
                product = next((node for node in detail if local_name(node) == "prod"), None)
                if product is None:
                    continue
                name = child_text(product, "xProd")
                quantity = _nfce_decimal(child_text(product, "qCom") or "")
                unit_price = _nfce_decimal(child_text(product, "vUnCom") or "")
                line_total = _nfce_decimal(child_text(product, "vProd") or "")
                if name and quantity and unit_price and unit_price > 0:
                    items.append({"name": name[:160], "quantity": quantity,
                                  "unit": (child_text(product, "uCom") or "un")[:20],
                                  "unit_price": round(unit_price, 2),
                                  "line_total": round(line_total if line_total is not None else quantity * unit_price, 2)})
            text = " ".join(node.text.strip() for node in root.iter() if node.text and node.text.strip())
            return items, text
        except ET.ParseError:
            pass

    parser = _NfceHTMLParser()
    parser.feed(content)
    items = []
    rows = parser.rows
    for row in rows:
        normalized = [re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", cell).encode("ascii", "ignore").decode().lower()).strip() for cell in row]
        description_index = next((i for i, cell in enumerate(normalized) if any(w in cell for w in ("descricao", "produto", "mercadoria"))), None)
        if description_index is None:
            continue
        header = normalized
        quantity_index = next((i for i, cell in enumerate(header) if any(w in cell for w in ("qtd", "qtde", "quantidade"))), None)
        unit_index = next((i for i, cell in enumerate(header) if re.sub(r"[^a-z]", "", cell.strip()) in ("un", "und", "unidade")), None)
        unit_price_index = next((i for i, cell in enumerate(header) if any(w in cell for w in ("valor unit", "preco unit", "vl unit"))), None)
        total_index = next((i for i, cell in enumerate(header) if any(w in cell for w in ("valor total", "vl total")) or cell.strip() == "total"), None)
        if quantity_index is None or (unit_price_index is None and total_index is None):
            continue
        header_index = rows.index(row)
        for data_row in rows[header_index + 1:]:
            if len(data_row) <= description_index:
                continue
            name = re.sub(r"\s+", " ", data_row[description_index]).strip()
            if len(name) < 2 or name.lower() in ("descricao", "produto", "mercadoria"):
                continue
            quantity = _nfce_decimal(data_row[quantity_index]) if quantity_index < len(data_row) else None
            unit_price = _nfce_decimal(data_row[unit_price_index]) if unit_price_index is not None and unit_price_index < len(data_row) else None
            line_total = _nfce_decimal(data_row[total_index]) if total_index is not None and total_index < len(data_row) else None
            if unit_price is None and line_total is not None and quantity and quantity > 0:
                unit_price = line_total / quantity
            if line_total is None and unit_price is not None and quantity:
                line_total = unit_price * quantity
            if not quantity or not unit_price or unit_price <= 0:
                continue
            unit = data_row[unit_index][:20] if unit_index is not None and unit_index < len(data_row) else "un"
            items.append({"name": name[:160], "quantity": quantity, "unit": unit or "un",
                          "unit_price": round(unit_price, 2), "line_total": round(line_total or unit_price * quantity, 2)})
        if items:
            break
    # Some SEFAZ layouts render product rows with nested DIV/SPAN elements
    # instead of a semantic TABLE/TR structure. Recover only explicit
    # name/quantity/unit/unit-price/line-total sequences from visible text.
    if not items:
        cells = [re.sub(r"\\s+", " ", value).strip() for value in parser.all_text if value.strip()]
        unit_tokens = {"un", "und", "unid", "unidade", "kg", "g", "mg", "l", "lt", "ml", "pc", "pct", "cx", "fd", "dz"}
        seen = set()
        for idx, token in enumerate(cells):
            unit = re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", token).encode("ascii", "ignore").decode().lower())
            if unit not in unit_tokens or idx < 2 or idx + 2 >= len(cells):
                continue
            quantity = _nfce_decimal(cells[idx - 1])
            unit_price = _nfce_decimal(cells[idx + 1])
            line_total = _nfce_decimal(cells[idx + 2])
            if quantity is None or quantity <= 0 or unit_price is None or unit_price <= 0 or line_total is None:
                continue
            name_index = idx - 2
            # If a product code sits between the description and quantity,
            # use the preceding text as the product name.
            if name_index > 0 and re.fullmatch(r"[0-9]{1,20}", cells[name_index] or ""):
                name_index -= 1
            name = re.sub(r"\\s+", " ", cells[name_index]).strip()
            normalized_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
            if len(name) < 2 or any(word in normalized_name for word in ("descricao", "produto", "quantidade", "valor unit", "valor total")):
                continue
            key = (normalized_name, round(quantity, 4), round(unit_price, 2), round(line_total, 2))
            if key in seen:
                continue
            seen.add(key)
            items.append({"name": name[:160], "quantity": quantity, "unit": token[:20],
                          "unit_price": round(unit_price, 2), "line_total": round(line_total, 2)})
        if items:
            return items, " ".join(parser.all_text)
    return items, " ".join(parser.all_text)

def _nfce_similarity(left: str, right: str) -> float:
    def tokens(value):
        normalized = unicodedata.normalize("NFKD", value.lower()).encode("ascii", "ignore").decode()
        return set(re.findall(r"[a-z0-9]{2,}", normalized))
    a, b = tokens(left), tokens(right)
    if not a or not b:
        return 0.0
    overlap = len(a & b) / max(1, len(a | b))
    return max(SequenceMatcher(None, " ".join(sorted(a)), " ".join(sorted(b))).ratio(), overlap)


def _nfce_reconcile(receipt_items, shelf_items):
    results = []
    used_shelf = set()
    for receipt_item in receipt_items:
        candidates = [(float(_nfce_similarity(receipt_item["name"], shelf["name"])), idx, shelf)
                      for idx, shelf in enumerate(shelf_items) if idx not in used_shelf]
        score, shelf_idx, shelf = max(candidates, key=lambda x: x[0], default=(0.0, -1, None))
        if shelf is None or score < 0.62:
            results.append({**receipt_item, "match_status": "unmatched", "match_score": round(score, 3),
                            "price_status": "needs_review"})
            continue
        used_shelf.add(shelf_idx)
        shelf_price = float(shelf["price"])
        fiscal_price = float(receipt_item["unit_price"])
        difference = round((fiscal_price - shelf_price) * float(receipt_item["quantity"]), 2)
        results.append({**receipt_item, "match_status": "matched", "match_score": round(score, 3),
                        "shelf_name": shelf["name"], "shelf_unit_price": round(shelf_price, 2),
                        "difference_total": difference,
                        "price_status": "overcharged" if difference > 0.01 else "undercharged" if difference < -0.01 else "equal",
                        "shelf_captured_at": shelf.get("captured_at"),
                        "label_photo": shelf.get("label_photo")})
    for shelf_idx, shelf in enumerate(shelf_items):
        if shelf_idx not in used_shelf:
            results.append({"name": shelf["name"], "quantity": float(shelf.get("quantity") or 1),
                            "unit": shelf.get("unit") or "un", "unit_price": float(shelf["price"]),
                            "line_total": round(float(shelf["price"]) * float(shelf.get("quantity") or 1), 2),
                            "match_status": "missing_from_receipt", "match_score": 0.0,
                            "price_status": "needs_review", "shelf_captured_at": shelf.get("captured_at"),
                            "label_photo": shelf.get("label_photo")})
    return results


async def _nfce_fetch_page(initial_url):
    # Prefer a real Chromium session: several SEFAZ portals render item tables
    # only after their JavaScript/ASP.NET lifecycle has completed.
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = await browser.new_page(
                user_agent="Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
                locale="pt-BR",
                viewport={"width": 412, "height": 915},
            )
            try:
                response = await page.goto(str(initial_url), wait_until="domcontentloaded", timeout=45000)
                if response and response.status in (403, 429):
                    await browser.close()
                    return None, f"O portal oficial bloqueou a consulta automatizada (HTTP {response.status})."
                # Wait for client-rendered DANFE rows; also allow slower postbacks.
                try:
                    await page.wait_for_function(
                        "() => document.body && (document.body.innerText.length > 100 || document.querySelectorAll('table tr, [id*=prod], [class*=prod]').length > 0)",
                        timeout=18000,
                    )
                except Exception:
                    pass
                await page.wait_for_timeout(1800)
                rendered = await page.content()
                visible = await page.locator("body").inner_text(timeout=5000)
                # Preserve visible rendered text in a safe hidden text node so
                # the existing parser can inspect text generated by JavaScript.
                escaped = html.escape(visible[:500000])
                rendered += "<div id='justpay-rendered-sefaz-text'>" + escaped + "</div>"
                if len(rendered) > 2_000_000:
                    rendered = rendered[:2_000_000]
                if rendered.strip():
                    return rendered, None
            finally:
                await browser.close()
    except ImportError:
        pass
    except Exception:
        # Fall back to the lightweight HTTP client for portals that do not
        # require JavaScript or when Chromium is temporarily unavailable.
        pass

    current = initial_url

    current = initial_url
    # SEFAZ-SP uses an ASP.NET public consultation portal. Establish a normal
    # browser session first so the QR request receives the portal cookies.
    browser_headers = {
        "User-Agent": "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "pt-BR,pt;q=0.9,en-US;q=0.7,en;q=0.6",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "Upgrade-Insecure-Requests": "1",
    }
    async with httpx.AsyncClient(timeout=httpx.Timeout(25.0), follow_redirects=False,
                                 headers=browser_headers) as client:
        parsed_initial = urlsplit(str(initial_url))
        base = f"{parsed_initial.scheme}://{parsed_initial.netloc}/"
        try:
            # Warm up only the same official host; keep cookies in this client.
            await client.get(base, headers={"Referer": base})
        except httpx.HTTPError:
            pass
        for attempt in range(5):
            response = await client.get(str(current), headers={
                "Referer": base,
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin" if attempt else "none",
                "Sec-Fetch-User": "?1",
            })
            if response.status_code in (301, 302, 303, 307, 308):
                location = response.headers.get("location")
                if not location:
                    return None, "O portal fiscal redirecionou sem informar o destino."
                from urllib.parse import urljoin
                next_url = urljoin(str(current), location)
                redirected = urlsplit(next_url)
                redirected_host = (redirected.hostname or "").lower().rstrip(".")
                if (redirected.scheme.lower() != "https" or not redirected_host.endswith(".gov.br")
                        or redirected.port not in (None, 443) or redirected.username or redirected.password
                        or not any(token in redirected_host for token in ("nfce", "fazenda", "sefaz", "svrs", "nfe", "dfe"))):
                    return None, "O portal fiscal tentou redirecionar para um endereço fora dos domínios oficiais permitidos."
                current = redirected.geturl()
                continue
            if response.status_code in (403, 429):
                return None, f"O portal oficial bloqueou a consulta automatizada (HTTP {response.status_code}). Abra a consulta oficial e tente novamente."
            if response.status_code != 200:
                return None, f"O portal oficial respondeu HTTP {response.status_code}; a consulta não pôde ser importada."
            if len(response.content) > 2_000_000:
                return None, "A resposta do portal excedeu o limite seguro de leitura."
            body = response.text
            if not body.strip():
                return None, "O portal oficial retornou uma página vazia."
            return body, None
    return None, "O portal fiscal excedeu o limite de redirecionamentos."

@app.post("/api/consumer/receipts/import")
async def consumer_import_receipt(payload: ConsumerReceiptImportRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    parsed_url, host, access_key = _nfce_host_and_key(payload.qr_payload)
    official_html = payload.official_page_html
    official_text = payload.official_page_text or ""
    if official_html is not None:
        if not payload.official_page_url:
            raise HTTPException(status_code=422, detail="A consulta enviada pelo aplicativo não contém o endereço oficial de origem.")
        try:
            rendered_url, rendered_host, rendered_key = _nfce_host_and_key(payload.official_page_url)
        except HTTPException:
            raise HTTPException(status_code=422, detail="O conteúdo enviado não corresponde ao portal oficial da NFC-e informado no QR Code.")
        if rendered_host != host or rendered_key != access_key:
            raise HTTPException(status_code=422, detail="A página SEFAZ enviada não corresponde à chave de acesso do QR Code lido.")
        from xml.sax.saxutils import escape as xml_escape
        rendered_document = official_html + "<div id='justpay-visible-sefaz-text'>" + xml_escape(official_text[:500000]) + "</div>"
        html = rendered_document[:2000000]
        fetch_error = None
    else:
        try:
            html, fetch_error = await _nfce_fetch_page(parsed_url.geturl())
        except httpx.HTTPError:
            html, fetch_error = None, "Não foi possível conectar ao portal fiscal agora."
    items, page_text = _nfce_parse_items(html) if html else ([], "")
    ai_parse_provider = None
    if not items and len(page_text.strip()) >= 40:
        safe_text = re.sub(r"(?i)\b\d{11,14}\b", "[DOCUMENTO]", page_text)
        safe_text = re.sub(r"(?i)(?:\+?55\s*)?(?:\(?\d{2}\)?\s*)?9?\d{4}[- ]?\d{4}", "[TELEFONE]", safe_text)
        try:
            ai_result = await assistant_reply(message="Extraia os itens desta página fiscal. Texto da NFC-e:\n" + safe_text[:14000], images=[], task="consumer_nfce_parse", authorization=authorization)
            ai_action = ai_result.get("action") if isinstance(ai_result, dict) else None
            if isinstance(ai_action, dict) and ai_action.get("type") == "nfce_items":
                items = ai_action.get("items") or []
                if ai_action.get("total_amount") is not None:
                    ai_parse_provider = ai_result.get("provider")
        except Exception:
            items = []
    reconciliation = _nfce_reconcile(items, [item.model_dump() for item in payload.shelf_items])
    total_match = re.search(r"(?:valor\s+total(?:\s+da\s+nota)?|total\s+a\s+pagar)[^0-9]{0,40}(?:R\$\s*)?([0-9.]+,[0-9]{2})", page_text, re.I)
    total_amount = _nfce_decimal(total_match.group(1)) if total_match else (round(sum(x["line_total"] for x in items), 2) if items else None)
    date_match = re.search(r"([0-3]?[0-9]/[01]?[0-9]/20[0-9]{2}(?:\s+[0-2]?[0-9]:[0-5][0-9](?::[0-5][0-9])?)?)", page_text)
    issued_at = None
    if date_match:
        for fmt in ("%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
            try:
                issued_at = datetime.strptime(date_match.group(1), fmt).replace(tzinfo=timezone.utc).isoformat()
                break
            except ValueError:
                continue
    parse_status = "parsed" if items else "unavailable" if fetch_error else "manual_review"
    page_lower = (page_text or "").lower()
    captcha_required = any(marker in page_lower for marker in (
        "digite os caracteres da imagem", "caracteres da imagem", "captcha",
        "seu navegador não da suporte a javascript", "seu navegador não dá suporte a javascript",
        "forneça os dados abaixo"
    ))
    status_message = fetch_error or (None if items else (
        "A consulta pública da SEFAZ solicitou validação visual (CAPTCHA) ou execução de JavaScript. O servidor não pode resolver essa etapa em nome do consumidor. Abra a consulta oficial, conclua a validação e importe o DANFE completo para conferir os itens."
        if captcha_required else
        "A página oficial foi acessada, mas não entregou os detalhes dos produtos em conteúdo legível. Não foi feita comparação nem inferência de itens."
    ))
    body = {
        "user_id": user_id, "access_key": access_key, "qr_host": host,
        "issued_at": issued_at, "total_amount": total_amount,
        "items": items, "shelf_items": [item.model_dump() for item in payload.shelf_items],
        "reconciliation": reconciliation, "ai_parse_provider": ai_parse_provider, "parse_status": parse_status,
        "status_message": status_message, "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    existing = await _admin_request("GET", "/rest/v1/justpay_consumer_receipts",
        params={"select": "id", "user_id": f"eq.{user_id}", "access_key": f"eq.{access_key}", "limit": "1"})
    if existing:
        saved = await _admin_request("PATCH", "/rest/v1/justpay_consumer_receipts",
            params={"user_id": f"eq.{user_id}", "access_key": f"eq.{access_key}"}, body=body)
    else:
        saved = await _admin_request("POST", "/rest/v1/justpay_consumer_receipts", body=body)
    receipt_id = saved[0]["id"] if isinstance(saved, list) and saved else (existing[0]["id"] if existing else None)

    # A private receipt becomes an aggregate purchase event only when the fiscal item list
    # was extracted and the consumer has active aggregate-analytics consent.
    # Raw receipt images, shelf evidence, CPF and the un-hashed access key are never shared.
    analytics_shared = False
    analytics_status = "awaiting_verified_items" if parse_status != "parsed" else "consent_not_granted"
    analytics_event_id = None
    analytics_validation_status = None
    if parse_status == "parsed" and isinstance(items, list) and 1 <= len(items) <= 100:
        try:
            consent = await _consumer_consent(user_id)
            if consent and consent.get("aggregate_analytics") is True and not consent.get("revoked_at"):
                purchase_items = []
                for item in items:
                    if not isinstance(item, dict):
                        raise ValueError("item fiscal inválido")
                    name = str(item.get("name") or "").strip()[:160]
                    quantity = float(item.get("quantity") or 0)
                    unit_price = float(item.get("unit_price") or 0)
                    line_total = float(item.get("line_total") if item.get("line_total") is not None else quantity * unit_price)
                    if not name or quantity <= 0 or unit_price < 0 or line_total < 0:
                        raise ValueError("campos fiscais incompletos")
                    purchase_items.append({
                        "product_id": None, "product_name": name,
                        "category": str(item.get("category") or "Geral")[:80],
                        "quantity": quantity, "unit": str(item.get("unit") or "un")[:20],
                        "unit_price": unit_price, "line_total": line_total,
                    })
                fingerprint = hashlib.sha256(access_key.encode("ascii")).hexdigest()
                event_result = await _admin_request(
                    "POST", "/rest/v1/rpc/justpay_record_consumer_purchase",
                    body={
                        "p_user_id": user_id, "p_store_id": None,
                        "p_occurred_at": issued_at or datetime.now(timezone.utc).isoformat(),
                        "p_source": "receipt",
                        "p_total_amount": total_amount if total_amount is not None else sum(x["line_total"] for x in purchase_items),
                        "p_receipt_fingerprint": fingerprint, "p_sharing_scope": "aggregate",
                        "p_consent_version": consent.get("consent_version"), "p_items": purchase_items,
                    },
                )
                if isinstance(event_result, dict) and event_result.get("event_id"):
                    analytics_shared = True
                    analytics_event_id = event_result["event_id"]
                    analytics_validation_status = event_result.get("validation_status")
                    analytics_status = "duplicate" if event_result.get("duplicate") else "received"
                else:
                    analytics_status = "sync_failed"
            else:
                analytics_status = "consent_not_granted"
        except Exception as exc:
            logging.getLogger("justpay.consumer").warning(
                "Receipt analytics sync failed (%s)", type(exc).__name__
            )
            analytics_status = "sync_failed"
    elif parse_status == "parsed" and len(items) > 100:
        analytics_status = "item_limit_exceeded"

    return {"status": parse_status, "saved": True, "receipt_id": receipt_id,
            "access_key": access_key, "issuer_host": host, "issued_at": issued_at,
            "total_amount": total_amount, "items": items, "items_count": len(items), "ai_parse_provider": ai_parse_provider,
            "reconciliation": reconciliation, "shelf_items": [item.model_dump() for item in payload.shelf_items], "discrepancies": [x for x in reconciliation if x.get("price_status") in ("overcharged", "undercharged", "needs_review")], "status_message": status_message,
            "history_scope": "private_to_account", "analytics_shared": analytics_shared,
            "analytics_status": analytics_status, "analytics_event_id": analytics_event_id,
            "analytics_validation_status": analytics_validation_status,
            "status_extracao": "SUCESSO" if parse_status == "parsed" and items else "PENDENTE"}


@app.post("/api/consumer/receipts/ocr")
async def consumer_receipt_image_ocr(payload: ConsumerReceiptImageOCRRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    image = payload.receipt_image.strip()
    if not re.fullmatch(r"data:image/(?:jpeg|png|webp);base64,[A-Za-z0-9+/=]+", image):
        raise HTTPException(status_code=422, detail="Imagem inválida. Envie uma foto JPEG, PNG ou WebP.")
    try:
        result = await assistant_reply(
            message="Leia o cupom fiscal completo da imagem. Extraia itens, quantidade, preço unitário, total por linha e total geral.",
            images=[image], task="consumer_receipt_image_ocr", authorization=authorization,
        )
    except HTTPException:
        raise
    action = result.get("action") if isinstance(result, dict) else None
    if not isinstance(action, dict) or action.get("type") != "receipt_image_items":
        raise HTTPException(status_code=502, detail="A IA não retornou uma extração fiscal estruturada.")
    items = action.get("items") if isinstance(action.get("items"), list) else []
    total_amount = action.get("total_amount")
    if not items:
        raise HTTPException(status_code=422, detail="Não foi possível ler itens suficientes. Fotografe o cupom inteiro, plano e com boa iluminação.")
    low_confidence = [item for item in items if float(item.get("confidence") or 0) < 0.72]
    row = await _admin_request("POST", "/rest/v1/justpay_consumer_receipt_image_audits", body={
        "user_id": user_id, "extracted_items": items, "cart_snapshot": [],
        "reconciliation": [], "total_amount": total_amount,
        "audit_status": "extracted", "provider": result.get("provider"),
    })
    if not isinstance(row, list) or not row:
        raise HTTPException(status_code=502, detail="A extração foi feita, mas não foi confirmada no histórico.")
    return {"audit_id": row[0].get("id"), "status": "extracted", "items": items,
            "items_count": len(items), "total_amount": total_amount,
            "total_confidence": action.get("total_confidence"),
            "needs_manual_review": bool(low_confidence) or total_amount is None,
            "low_confidence_items": len(low_confidence), "provider": result.get("provider")}


@app.post("/api/consumer/receipts/compare")
async def consumer_receipt_image_compare(payload: ConsumerReceiptImageCompareRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    rows = await _admin_request("GET", "/rest/v1/justpay_consumer_receipt_image_audits",
        params={"select": "id,user_id,extracted_items,total_amount,audit_status",
                "id": f"eq.{payload.audit_id}", "user_id": f"eq.{user_id}", "limit": "1"})
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=404, detail="Leitura fiscal não encontrada para esta conta.")
    record = rows[0]
    extracted = record.get("extracted_items") if isinstance(record.get("extracted_items"), list) else []
    shelf = [item.model_dump() for item in payload.shelf_items]
    reconciliation = _nfce_reconcile(extracted, shelf)
    review = (record.get("total_amount") is None or any(float(item.get("confidence") or 0) < 0.72 for item in extracted) or any(item.get("price_status") == "needs_review" or float(item.get("match_score") or 0) < 0.72 for item in reconciliation))
    divergences = [item for item in reconciliation if item.get("price_status") in ("overcharged", "undercharged")]
    status = "needs_review" if review else "divergence" if divergences else "validated"
    updated = await _admin_request("PATCH", "/rest/v1/justpay_consumer_receipt_image_audits",
        params={"id": f"eq.{payload.audit_id}", "user_id": f"eq.{user_id}"},
        body={"cart_snapshot": shelf, "reconciliation": reconciliation, "audit_status": status,
              "updated_at": datetime.now(timezone.utc).isoformat()})
    if not isinstance(updated, list) or not updated:
        raise HTTPException(status_code=502, detail="O resultado da auditoria não foi confirmado no banco.")
    return {"audit_id": payload.audit_id, "status": status, "reconciliation": reconciliation,
            "divergences": divergences, "total_difference": round(sum(float(x.get("difference_total") or 0) for x in divergences), 2),
            "items_count": len(extracted), "receipt_total": record.get("total_amount"),
            "message": "Há itens que precisam de revisão manual." if status == "needs_review" else
                       "Divergências identificadas entre gôndola e cupom." if status == "divergence" else
                       "Tudo certo! Nenhuma divergência encontrada nos itens comparáveis."}


@app.get("/api/manager/receipt-image-audits")
async def manager_receipt_image_audits(authorization: str | None = Header(default=None), limit: int = 100):
    await _verify_manager_owner(authorization)
    limit = max(1, min(int(limit), 200))
    rows = await _admin_request("GET", "/rest/v1/justpay_consumer_receipt_image_audits",
        params={"select": "id,extracted_items,reconciliation,total_amount,audit_status,provider,created_at,updated_at",
                "order": "created_at.desc", "limit": str(limit)})
    return {"audits": rows if isinstance(rows, list) else [], "count": len(rows) if isinstance(rows, list) else 0}


@app.get("/api/consumer/receipts")
async def consumer_list_receipts(authorization: str | None = Header(default=None), limit: int = 20):
    user_id = await _verify_supabase_user(authorization)
    rows = await _admin_request("GET", "/rest/v1/justpay_consumer_receipts",
        params={"select": "id,access_key,qr_host,issued_at,total_amount,items,shelf_items,reconciliation,parse_status,status_message,created_at",
                "user_id": f"eq.{user_id}", "order": "created_at.desc", "limit": str(min(50, max(1, limit)))})
    return {"receipts": rows if isinstance(rows, list) else [], "count": len(rows) if isinstance(rows, list) else 0}


async def _consumer_consent(user_id: str):
    rows = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "consent_version,aggregate_analytics,detailed_analytics,location_while_using,granted_at,revoked_at",
                "user_id": f"eq.{user_id}", "limit": "1"},
    )
    return rows[0] if isinstance(rows, list) and rows else None


@app.get("/api/manager/consumer-carts")
async def manager_consumer_carts(
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Owner-only view of the owner's own cart and carts shared with detailed consent."""
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    owner_id = await _verify_manager_owner(authorization)
    profiles = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_profiles",
        params={"select": "user_id,shopping_list,cart,created_at,updated_at", "limit": "1000"},
    )
    consents = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "user_id,detailed_analytics,revoked_at", "limit": "1000"},
    )
    detailed_ids = {
        str(row.get("user_id")) for row in (consents if isinstance(consents, list) else [])
        if row.get("detailed_analytics") is True and row.get("revoked_at") is None
    }

    def normalize_items(value):
        normalized = []
        if not isinstance(value, list):
            return normalized
        for raw in value[:200]:
            if not isinstance(raw, dict):
                continue
            name = str(raw.get("name") or raw.get("product_name") or raw.get("productName") or raw.get("title") or "").strip()[:160]
            if not name:
                continue
            try:
                quantity = float(raw.get("quantity", raw.get("qty", 1)) or 1)
                if quantity <= 0 or quantity > 100000:
                    quantity = 1.0
            except (TypeError, ValueError):
                quantity = 1.0
            try:
                unit_price = float(raw.get("unit_price", raw.get("price"))) if raw.get("unit_price", raw.get("price")) is not None else None
                if unit_price is not None and (unit_price < 0 or unit_price > 100000000):
                    unit_price = None
            except (TypeError, ValueError):
                unit_price = None
            try:
                line_total = float(raw.get("line_total")) if raw.get("line_total") is not None else (
                    round(quantity * unit_price, 2) if unit_price is not None else None
                )
            except (TypeError, ValueError):
                line_total = round(quantity * unit_price, 2) if unit_price is not None else None
            normalized.append({
                "name": name, "quantity": quantity, "unit": str(raw.get("unit") or "un")[:20],
                "unit_price": unit_price, "line_total": line_total,
                "category": str(raw.get("category") or "Geral")[:80],
                "source": (str(raw.get("source")).strip()[:40] if raw.get("source") else None),
                "price_type": (str(raw.get("priceType") or raw.get("price_type")).strip()[:40] if (raw.get("priceType") or raw.get("price_type")) else None),
                "captured_at": raw.get("labelCapturedAt") or raw.get("captured_at"),
                "has_label_evidence": bool(raw.get("labelPhoto") or raw.get("label_photo")),
                "ean": str(raw.get("ean") or raw.get("barcode") or "")[:14] or None,
            })
        return normalized

    accounts = []
    for profile in (profiles if isinstance(profiles, list) else []):
        profile_user_id = str(profile.get("user_id") or "")
        is_owner_data = profile_user_id == owner_id
        if not is_owner_data and profile_user_id not in detailed_ids:
            continue
        cart_items = normalize_items(profile.get("cart"))
        list_items = normalize_items(profile.get("shopping_list"))
        if not cart_items and not list_items:
            continue
        accounts.append({
            "scope": "sua_conta" if is_owner_data else "compartilhamento_detalhado",
            "created_at": profile.get("created_at"),
            "updated_at": profile.get("updated_at"),
            "cart_items": cart_items, "shopping_list_items": list_items,
        })

    return {
        "accounts": accounts,
        "summary": {
            "visible_accounts": len(accounts),
            "active_carts": sum(1 for account in accounts if account["cart_items"]),
            "cart_items": sum(len(account["cart_items"]) for account in accounts),
            "shopping_list_items": sum(len(account["shopping_list_items"]) for account in accounts),
        },
        "privacy": {
            "own_account_visible": True,
            "other_accounts_require_detailed_consent": True,
            "purchase_status": "not_finalized",
        },
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/consumer/consent")
async def consumer_get_consent(authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    consent = await _consumer_consent(user_id)
    if not consent:
        return {"consent": None}
    return {"consent": consent}


@app.put("/api/consumer/consent")
async def consumer_set_consent(payload: ConsumerConsentRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    if payload.detailed_analytics and not payload.aggregate_analytics:
        raise HTTPException(status_code=422, detail="O compartilhamento detalhado exige também autorização para análise agregada.")
    granted = payload.aggregate_analytics or payload.detailed_analytics or payload.location_while_using
    now = datetime.now(timezone.utc).isoformat()
    body = {
        "user_id": user_id,
        "consent_version": payload.consent_version,
        "aggregate_analytics": payload.aggregate_analytics,
        "detailed_analytics": payload.detailed_analytics,
        "location_while_using": payload.location_while_using,
        "granted_at": now if granted else None,
        "revoked_at": None if granted else now,
        "updated_at": now,
    }
    existing = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "user_id", "user_id": f"eq.{user_id}", "limit": "1"},
    )
    if existing:
        rows = await _admin_request(
            "PATCH", "/rest/v1/justpay_user_consents",
            params={"user_id": f"eq.{user_id}"},
            body={key: value for key, value in body.items() if key != "user_id"},
        )
    else:
        rows = await _admin_request("POST", "/rest/v1/justpay_user_consents", body=body)
    if not payload.location_while_using:
        # Revoke the latest precise location immediately; the Manager must not keep showing it.
        await _admin_request(
            "DELETE", "/rest/v1/justpay_consumer_location_sessions",
            params={"user_id": f"eq.{user_id}"},
        )
    return {"status": "saved", "consent": rows[0] if isinstance(rows, list) and rows else body}


@app.post("/api/consumer/location")
async def consumer_share_location(
    payload: ConsumerLocationRequest,
    authorization: str | None = Header(default=None),
):
    """Store one short-lived precise location only while the user has explicitly consented."""
    user_id = await _verify_supabase_user(authorization)
    consent = await _consumer_consent(user_id)
    if not consent or not consent.get("location_while_using") or consent.get("revoked_at"):
        raise HTTPException(status_code=403, detail="Autorize a localização durante o uso antes de compartilhar as coordenadas.")
    now = datetime.now(timezone.utc)
    # Opportunistic cleanup keeps expired precise positions from accumulating.
    await _admin_request(
        "DELETE", "/rest/v1/justpay_consumer_location_sessions",
        params={"expires_at": "lte." + now.isoformat()},
    )
    body = {
        "user_id": user_id,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "accuracy_m": payload.accuracy_m,
        "captured_at": now.isoformat(),
        "expires_at": (now + timedelta(minutes=10)).isoformat(),
        "updated_at": now.isoformat(),
    }
    existing = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_location_sessions",
        params={"select": "user_id", "user_id": f"eq.{user_id}", "limit": "1"},
    )
    if existing:
        rows = await _admin_request(
            "PATCH", "/rest/v1/justpay_consumer_location_sessions",
            params={"user_id": f"eq.{user_id}"},
            body={key: value for key, value in body.items() if key != "user_id"},
        )
    else:
        rows = await _admin_request("POST", "/rest/v1/justpay_consumer_location_sessions", body=body)
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=502, detail="As coordenadas não foram confirmadas no banco.")
    return {
        "status": "shared",
        "captured_at": body["captured_at"],
        "expires_at": body["expires_at"],
        "accuracy_m": payload.accuracy_m,
    }


@app.get("/api/consumer/profile")
async def consumer_get_profile(authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    rows = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_profiles",
        params={"select": "user_id,display_name,email,alert_limit,shopping_list,cart,latest_proof,created_at,updated_at",
                "user_id": f"eq.{user_id}", "limit": "1"},
    )
    return {"profile": rows[0] if isinstance(rows, list) and rows else None}


@app.patch("/api/consumer/profile")
async def consumer_update_profile(payload: ConsumerProfileUpdate, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=422, detail="Nenhuma alteração de perfil foi informada.")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    existing = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_profiles",
        params={"select": "user_id", "user_id": f"eq.{user_id}", "limit": "1"},
    )
    if existing:
        rows = await _admin_request(
            "PATCH", "/rest/v1/justpay_consumer_profiles",
            params={"user_id": f"eq.{user_id}"},
            body=updates,
        )
    else:
        rows = await _admin_request(
            "POST", "/rest/v1/justpay_consumer_profiles",
            body={"user_id": user_id, **updates},
        )
    if not isinstance(rows, list) or not rows:
        raise HTTPException(status_code=502, detail="O perfil não foi confirmado no banco de dados.")
    return {"status": "saved", "profile": rows[0]}


@app.get("/api/consumer/stores")
async def consumer_list_stores(authorization: str | None = Header(default=None), city: str | None = None, state: str | None = None):
    await _verify_supabase_user(authorization)
    params = {"select": "id,name,brand,address,city,state,latitude,longitude,verification_status,updated_at",
              "active": "eq.true", "verification_status": "eq.verified", "order": "name.asc", "limit": "500"}
    if city:
        params["city"] = f"ilike.*{city[:80]}*"
    if state:
        params["state"] = f"ilike.*{state[:2]}*"
    rows = await _admin_request("GET", "/rest/v1/justpay_stores", params=params)
    return {"stores": rows if isinstance(rows, list) else [], "count": len(rows) if isinstance(rows, list) else 0}


@app.post("/api/consumer/purchases")
async def consumer_record_purchase(payload: ConsumerPurchaseRequest, authorization: str | None = Header(default=None)):
    user_id = await _verify_supabase_user(authorization)
    consent = await _consumer_consent(user_id)
    if not consent or consent.get("revoked_at") or not consent.get("aggregate_analytics"):
        raise HTTPException(status_code=403, detail="Autorize a análise agregada antes de compartilhar registros de compra.")
    sharing_scope = "detailed" if consent.get("detailed_analytics") else "aggregate"
    from uuid import UUID
    if payload.store_id:
        try:
            UUID(payload.store_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Identificador de supermercado inválido.") from exc
    for item in payload.items:
        if item.product_id:
            try:
                UUID(item.product_id)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail="Identificador de produto inválido.") from exc

    if payload.source == "receipt":
        fingerprint = (payload.receipt_fingerprint or "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
            raise HTTPException(status_code=422, detail="Para recibos, informe a impressão digital SHA-256 do arquivo (64 caracteres hexadecimais).")
    else:
        fingerprint = (payload.receipt_fingerprint or "").strip().lower() or None

    # A store is assigned only when the consumer explicitly selects a verified store.
    # Nearby coordinates are never treated as proof that a purchase occurred there.
    store_id = payload.store_id
    if store_id:
        stores = await _admin_request(
            "GET", "/rest/v1/justpay_stores",
            params={"select": "id", "id": f"eq.{store_id}", "active": "eq.true",
                    "verification_status": "eq.verified", "limit": "1"},
        )
        if not stores:
            raise HTTPException(status_code=422, detail="Supermercado não encontrado ou ainda não verificado.")

    occurred = payload.occurred_at
    if occurred.tzinfo is None:
        raise HTTPException(status_code=422, detail="Informe a data da compra com fuso horário.")

    rpc_body = {
        "p_user_id": user_id,
        "p_store_id": store_id,
        "p_occurred_at": occurred.astimezone(timezone.utc).isoformat(),
        "p_source": payload.source,
        "p_total_amount": payload.total_amount,
        "p_receipt_fingerprint": fingerprint,
        "p_sharing_scope": sharing_scope,
        "p_consent_version": consent["consent_version"],
        "p_items": [
            {
                "product_id": item.product_id,
                "product_name": item.product_name.strip(),
                "category": item.category.strip() or "Geral",
                "quantity": item.quantity,
                "unit": item.unit.strip() or "un",
                "unit_price": item.unit_price,
                "line_total": item.line_total,
            }
            for item in payload.items
        ],
    }
    result = await _admin_request(
        "POST", "/rest/v1/rpc/justpay_record_consumer_purchase", body=rpc_body
    )
    if not isinstance(result, dict) or not result.get("event_id"):
        raise HTTPException(status_code=502, detail="Não foi possível confirmar o registro atômico da compra.")
    if result.get("duplicate"):
        return {
            "status": "duplicate",
            "event_id": result["event_id"],
            "duplicate": True,
            "validation_status": result.get("validation_status", "existing"),
            "items_received": 0,
            "sharing_scope": sharing_scope,
        }
    return {
        "status": "received",
        "event_id": result["event_id"],
        "duplicate": False,
        "validation_status": result.get("validation_status", "pending"),
        "sharing_scope": sharing_scope,
        "items_received": result.get("items_received", len(payload.items)),
    }


@app.get("/api/manager/consumer-locations")
async def manager_consumer_locations(
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Owner-only exact locations shared during an active, consented consumer session."""
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    await _verify_manager_owner(authorization)
    now = datetime.now(timezone.utc)
    await _admin_request(
        "DELETE", "/rest/v1/justpay_consumer_location_sessions",
        params={"expires_at": "lte." + now.isoformat()},
    )
    rows = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_location_sessions",
        params={
            "select": "user_id,latitude,longitude,accuracy_m,captured_at,expires_at",
            "expires_at": "gt." + now.isoformat(),
            "order": "captured_at.desc",
            "limit": "1000",
        },
    )
    consents = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "user_id,location_while_using,revoked_at", "limit": "1000"},
    )
    allowed = {
        str(row.get("user_id")) for row in (consents if isinstance(consents, list) else [])
        if row.get("location_while_using") is True and row.get("revoked_at") is None
    }
    # Match consented, short-lived consumer positions against the Manager's verified store registry.
    # A nearby store is a geographic lead, not proof that the consumer visited or purchased there.
    store_rows = await _admin_request(
        "GET", "/rest/v1/justpay_stores",
        params={
            "select": "id,name,brand,address,city,state,latitude,longitude",
            "active": "eq.true",
            "verification_status": "eq.verified",
            "limit": "2000",
        },
    )
    verified_stores = [
        store for store in (store_rows if isinstance(store_rows, list) else [])
        if store.get("latitude") is not None and store.get("longitude") is not None
    ]

    def distance_km(lat1, lon1, lat2, lon2):
        earth_radius_km = 6371.0088
        p1, p2 = math.radians(float(lat1)), math.radians(float(lat2))
        dp = math.radians(float(lat2) - float(lat1))
        dl = math.radians(float(lon2) - float(lon1))
        value = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * earth_radius_km * math.asin(min(1.0, math.sqrt(value)))

    locations = []
    for row in rows if isinstance(rows, list) else []:
        user_id = str(row.get("user_id") or "")
        if not user_id or user_id not in allowed:
            continue
        latitude, longitude = row.get("latitude"), row.get("longitude")
        nearby_markets = []
        for store in verified_stores:
            try:
                distance = distance_km(latitude, longitude, store["latitude"], store["longitude"])
            except (TypeError, ValueError, KeyError):
                continue
            if distance <= 10:
                nearby_markets.append({
                    "id": store.get("id"),
                    "name": store.get("name"),
                    "brand": store.get("brand"),
                    "address": store.get("address"),
                    "city": store.get("city"),
                    "state": store.get("state"),
                    "distance_km": round(distance, 2),
                })
        nearby_markets.sort(key=lambda market: market["distance_km"])
        locations.append({
            "consumer_ref": "XXR-" + user_id.replace("-", "")[:8].upper(),
            "latitude": latitude,
            "longitude": longitude,
            "accuracy_m": row.get("accuracy_m"),
            "captured_at": row.get("captured_at"),
            "expires_at": row.get("expires_at"),
            "nearby_markets": nearby_markets[:5],
            "nearby_market_count": len(nearby_markets),
            "market_search_url": "https://www.google.com/maps/search/supermercados+e+mercados/@"
                + str(latitude) + "," + str(longitude) + ",14z",
            "status": "active",
        })
    return {
        "locations": locations,
        "count": len(locations),
        "verified_stores_in_registry": len(verified_stores),
        "consumers_with_nearby_verified_markets": sum(1 for location in locations if location["nearby_market_count"]),
        "matched_nearby_market_references": sum(location["nearby_market_count"] for location in locations),
        "matching_radius_km": 10,
        "retention_minutes": 10,
        "updated_at": now.isoformat(),
    }


@app.get("/api/manager/consumer-data-audit")
async def manager_consumer_data_audit(
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Owner-only data-contract audit; returns coverage counts, never consumer PII or raw baskets."""
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    owner_id = await _verify_manager_owner(authorization)
    profiles = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_profiles",
        params={"select": "user_id,shopping_list,cart,latest_proof,updated_at", "limit": "5000"},
    )
    consents = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "user_id,aggregate_analytics,location_while_using,revoked_at", "limit": "5000"},
    )
    consent_by_user = {
        str(row.get("user_id")): row for row in (consents if isinstance(consents, list) else [])
    }
    eligible_profiles = []
    for profile in profiles if isinstance(profiles, list) else []:
        user_id = str(profile.get("user_id") or "")
        consent = consent_by_user.get(user_id, {})
        if user_id == owner_id or (
            consent.get("aggregate_analytics") is True and consent.get("revoked_at") is None
        ):
            eligible_profiles.append(profile)

    def as_items(value):
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []

    carts = [item for profile in eligible_profiles for item in as_items(profile.get("cart"))]
    lists = [item for profile in eligible_profiles for item in as_items(profile.get("shopping_list"))]
    aggregate_consent_users = {
        str(row.get("user_id")) for row in (consents if isinstance(consents, list) else [])
        if row.get("aggregate_analytics") is True and row.get("revoked_at") is None
    }
    purchase_events = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_events",
        params={"select": "id,user_id,store_id,validation_status,occurred_at,sharing_scope", "limit": "10000"},
    )
    all_events = purchase_events if isinstance(purchase_events, list) else []
    events = [
        row for row in all_events
        if row.get("sharing_scope") == "aggregate"
        and str(row.get("user_id") or "") in aggregate_consent_users
    ]
    aggregate_event_ids = {str(row.get("id")) for row in events if row.get("id")}
    purchase_items = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_items",
        params={"select": "event_id,product_name_snapshot,category_snapshot,quantity,unit,unit_price,line_total",
                "limit": "20000"},
    )
    all_fiscal_items = purchase_items if isinstance(purchase_items, list) else []
    fiscal_items = [
        row for row in all_fiscal_items
        if str(row.get("event_id") or "") in aggregate_event_ids
    ]
    locations = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_location_sessions",
        params={"select": "user_id,expires_at", "expires_at": "gt." + datetime.now(timezone.utc).isoformat(),
                "limit": "5000"},
    )
    location_users = {
        str(row.get("user_id")) for row in (locations if isinstance(locations, list) else [])
    }
    location_users = {
        user_id for user_id in location_users
        if consent_by_user.get(user_id, {}).get("location_while_using") is True
        and consent_by_user.get(user_id, {}).get("revoked_at") is None
    }
    included_accounts = len({
        str(profile.get("user_id")) for profile in eligible_profiles if profile.get("user_id")
    })
    commercial_distinct = len({
        str(row.get("user_id")) for row in events if row.get("user_id")
    })
    commercial_ready = (
        commercial_distinct >= MINIMUM_COMMERCIAL_COHORT
        and len(fiscal_items) > 0
    )
    commercial_data_status = (
        "available" if commercial_ready
        else "insufficient_cohort" if commercial_distinct > 0
        else "empty"
    )
    return {
        "accounts_total": len(profiles) if isinstance(profiles, list) else 0,
        "accounts_included_by_consent_or_owner": included_accounts,
        "aggregate_consent_active": sum(
            1 for row in (consents if isinstance(consents, list) else [])
            if row.get("aggregate_analytics") is True and row.get("revoked_at") is None
        ),
        "location_consent_active": sum(
            1 for row in (consents if isinstance(consents, list) else [])
            if row.get("location_while_using") is True and row.get("revoked_at") is None
        ),
        "cart": {
            "items": len(carts),
            "profiles_with_latest_proof": sum(1 for profile in eligible_profiles if profile.get("latest_proof")),
            "items_with_name": sum(1 for item in carts if str(item.get("name") or item.get("product_name") or item.get("title") or "").strip()),
            "items_with_price": sum(1 for item in carts if item.get("price", item.get("unit_price")) is not None),
            "items_with_quantity": sum(1 for item in carts if item.get("qty", item.get("quantity")) is not None),
            "items_with_category": sum(1 for item in carts if str(item.get("category") or "").strip()),
            "items_with_source": sum(1 for item in carts if str(item.get("source") or "").strip()),
            "items_with_capture_time": sum(1 for item in carts if item.get("labelCapturedAt") or item.get("captured_at")),
            "items_with_ean": sum(1 for item in carts if item.get("ean") or item.get("barcode")),
            "items_with_label_evidence": sum(1 for item in carts if item.get("labelPhoto") or item.get("label_photo")),
        },
        "shopping_list": {"items": len(lists)},
        "purchases": {
            "events": len(events),
            "fiscal_items": len(fiscal_items),
            "events_with_store": sum(1 for row in events if row.get("store_id")),
            "validated_events": sum(1 for row in events if row.get("validation_status") == "validated"),
            "pending_events": sum(1 for row in events if row.get("validation_status") in ("pending", "needs_review")),
        },
        "locations": {"active_sessions": len(location_users)},
        "commercial_readiness": {
            "minimum_distinct_consumers": MINIMUM_COMMERCIAL_COHORT,
            "distinct_consumers_available": commercial_distinct,
            "data_status": commercial_data_status,
            "ready_for_b2b_cohort": commercial_ready,
        },
        "data_as_of": datetime.now(timezone.utc).isoformat(),
        "truncated": len(all_events) >= 10000 or len(all_fiscal_items) >= 20000,
    }


@app.get("/api/manager/consumer-accounts")
async def manager_consumer_accounts(
    authorization: str | None = Header(default=None),
    response: Response = None,
):
    """Owner-only consumer account registry with detail/aggregate consent boundaries."""
    if response is not None:
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    owner_id = await _verify_manager_owner(authorization)
    profiles = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_profiles",
        params={"select": "user_id,display_name,email,created_at,updated_at,cart,shopping_list,latest_proof",
                "order": "created_at.desc", "limit": "5000"},
    )
    consents = await _admin_request(
        "GET", "/rest/v1/justpay_user_consents",
        params={"select": "user_id,aggregate_analytics,detailed_analytics,location_while_using,revoked_at",
                "limit": "5000"},
    )
    consent_by_user = {
        str(row.get("user_id")): row for row in (consents if isinstance(consents, list) else [])
    }
    now = datetime.now(timezone.utc)
    locations = await _admin_request(
        "GET", "/rest/v1/justpay_consumer_location_sessions",
        params={"select": "user_id,expires_at", "expires_at": "gt." + now.isoformat(), "limit": "5000"},
    )
    active_location_ids = {
        str(row.get("user_id")) for row in (locations if isinstance(locations, list) else [])
    }
    accounts = []
    aggregate_accounts = 0
    aggregate_cart_items = 0
    aggregate_list_items = 0
    aggregate_location_accounts = 0
    for profile in profiles if isinstance(profiles, list) else []:
        user_id = str(profile.get("user_id") or "")
        consent = consent_by_user.get(user_id, {})
        own = user_id == owner_id
        aggregate = consent.get("aggregate_analytics") is True and consent.get("revoked_at") is None
        detailed = consent.get("detailed_analytics") is True and consent.get("revoked_at") is None
        location_active = (
            user_id in active_location_ids
            and consent.get("location_while_using") is True
            and consent.get("revoked_at") is None
        )
        cart_count = len(profile.get("cart")) if isinstance(profile.get("cart"), list) else 0
        list_count = len(profile.get("shopping_list")) if isinstance(profile.get("shopping_list"), list) else 0
        if aggregate:
            aggregate_accounts += 1
            aggregate_cart_items += cart_count
            aggregate_list_items += list_count
            if location_active:
                aggregate_location_accounts += 1
        if not own and not detailed:
            continue
        accounts.append({
            "consumer_ref": "Sua conta" if own else "XXR-" + user_id.replace("-", "")[:8].upper(),
            "scope": "conta_do_proprietario" if own else "consentimento_detalhado",
            "display_name": profile.get("display_name") if own else None,
            "email": profile.get("email") if own else None,
            "created_at": profile.get("created_at"),
            "updated_at": profile.get("updated_at"),
            "cart_items": cart_count,
            "shopping_list_items": list_count,
            "has_latest_proof": bool(profile.get("latest_proof")),
            "aggregate_consent": bool(aggregate),
            "location_consent": bool(consent.get("location_while_using") and consent.get("revoked_at") is None),
            "location_active": location_active,
        })
    return {
        "accounts": accounts,
        "summary": {
            "registered_accounts": len(profiles) if isinstance(profiles, list) else 0,
            "individual_accounts_visible": len(accounts),
            "aggregate_consent_accounts": aggregate_accounts,
            "aggregate_cart_items": aggregate_cart_items,
            "aggregate_list_items": aggregate_list_items,
            "aggregate_accounts_with_location": aggregate_location_accounts,
        },
        "privacy": {
            "other_accounts_require_detailed_consent_for_individual_view": True,
            "aggregate_only_accounts_are_counted_without_individual_identifiers": True,
            "exact_coordinates_are_available_only_in_the_owner_location_view": True,
        },
        "updated_at": now.isoformat(),
    }


@app.get("/api/manager/overview")
async def manager_platform_overview(authorization: str | None = Header(default=None)):
    """Owner-only aggregate operational counts for the JustPay consumer data platform."""
    await _verify_manager_owner(authorization)
    result = await _admin_request(
        "POST", "/rest/v1/rpc/justpay_manager_platform_overview", body={},
    )
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida ao carregar a visão geral da plataforma.")
    return result

@app.get("/api/manager/intelligence")
async def manager_commercial_intelligence(authorization: str | None = Header(default=None)):
    await _verify_manager_owner(authorization)
    result = await _admin_request(
        "POST", "/rest/v1/rpc/justpay_manager_commercial_intelligence",
        body={"p_minimum_users": MINIMUM_COMMERCIAL_COHORT},
    )
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="Resposta inválida ao calcular a inteligência comercial.")
    return result


@app.get("/api/consumer/stores/nearby")
async def consumer_nearby_stores(latitude: float, longitude: float, authorization: str | None = Header(default=None), radius_m: int = 5000):
    user_id = await _verify_supabase_user(authorization)
    consent = await _consumer_consent(user_id)
    if not consent or not consent.get("location_while_using") or consent.get("revoked_at"):
        raise HTTPException(status_code=403, detail="Ative o compartilhamento de localização durante o uso para consultar supermercados próximos.")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise HTTPException(status_code=422, detail="Coordenadas inválidas.")
    radius_m = max(100, min(radius_m, 20000))
    candidates = await _admin_request(
        "GET", "/rest/v1/justpay_stores",
        params={"select": "id,name,brand,address,city,state,latitude,longitude,updated_at",
                "active": "eq.true", "verification_status": "eq.verified", "limit": "1000"},
    )
    from math import radians, sin, cos, asin, sqrt
    nearby = []
    for store in candidates if isinstance(candidates, list) else []:
        if store.get("latitude") is None or store.get("longitude") is None:
            continue
        lat2, lon2 = float(store["latitude"]), float(store["longitude"])
        dlat, dlon = radians(lat2 - latitude), radians(lon2 - longitude)
        a = sin(dlat / 2) ** 2 + cos(radians(latitude)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
        distance = 6371000 * 2 * asin(sqrt(a))
        if distance <= radius_m:
            nearby.append({**store, "distance_m": round(distance)})
    nearby.sort(key=lambda row: row["distance_m"])
    return {"stores": nearby[:100], "count": min(len(nearby), 100), "radius_m": radius_m,
            "location_policy": "in_use_only", "coordinates_persisted": False}


class PurchaseReviewRequest(BaseModel):
    validation_status: Literal["validated", "rejected", "needs_review"]
    review_note: str = Field(default="", max_length=500)


@app.get("/api/manager/purchases/history")
async def manager_purchase_history(
    authorization: str | None = Header(default=None),
    period_days: int = 30,
    status: Literal["all", "validated", "rejected", "pending"] = "all",
    limit: int = 100,
):
    """Owner-only operational history. No consumer identifiers or receipt fingerprints are returned."""
    await _verify_manager_owner(authorization)
    from datetime import datetime, timedelta, timezone
    period_days = max(1, min(int(period_days), 365))
    limit = max(1, min(int(limit), 200))
    params = {
        "select": "id,store_id,occurred_at,source,total_amount,validation_status,created_at",
        "occurred_at": "gte." + (datetime.now(timezone.utc) - timedelta(days=period_days)).isoformat(),
        "order": "occurred_at.desc",
        "limit": str(limit),
    }
    if status != "all":
        params["validation_status"] = "eq." + status
    events = await _admin_request("GET", "/rest/v1/justpay_purchase_events", params=params)
    if not isinstance(events, list) or not events:
        return {"events": [], "count": 0, "period_days": period_days, "limit": limit}
    event_ids = [str(row["id"]) for row in events if row.get("id")]
    store_ids = sorted({str(row["store_id"]) for row in events if row.get("store_id")})
    items = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_items",
        params={
            "select": "event_id,product_name_snapshot,category_snapshot,quantity,unit,unit_price,line_total",
            "event_id": "in.(" + ",".join(event_ids) + ")",
            "order": "created_at.asc",
        },
    ) if event_ids else []
    stores = await _admin_request(
        "GET", "/rest/v1/justpay_stores",
        params={"select": "id,name,city,state", "id": "in.(" + ",".join(store_ids) + ")"},
    ) if store_ids else []
    store_map = {str(row["id"]): row for row in stores if isinstance(row, dict) and row.get("id")}
    item_map: dict[str, list[dict]] = {}
    for item in items if isinstance(items, list) else []:
        item_map.setdefault(str(item.get("event_id")), []).append({
            "product_name": item.get("product_name_snapshot"),
            "category": item.get("category_snapshot"),
            "quantity": item.get("quantity"),
            "unit": item.get("unit"),
            "unit_price": item.get("unit_price"),
            "line_total": item.get("line_total"),
        })
    result = []
    for event in events:
        store = store_map.get(str(event.get("store_id")), {})
        result.append({
            "event_id": event.get("id"),
            "occurred_at": event.get("occurred_at"),
            "source": event.get("source"),
            "total_amount": event.get("total_amount"),
            "validation_status": event.get("validation_status"),
            "store": {"name": store.get("name") or "Supermercado não identificado",
                      "city": store.get("city") or "", "state": store.get("state") or ""},
            "items": item_map.get(str(event.get("id")), []),
        })
    return {"events": result, "count": len(result), "period_days": period_days, "limit": limit}


@app.get("/api/manager/purchases/review-queue")
async def manager_purchase_review_queue(authorization: str | None = Header(default=None), limit: int = 50):
    """Owner-only queue for operational review; consumer identity is never returned."""
    await _verify_manager_owner(authorization)
    limit = max(1, min(int(limit), 100))
    events = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_events",
        params={
            "select": "id,store_id,occurred_at,source,total_amount,validation_status,created_at",
            "validation_status": "in.(pending,needs_review)",
            "order": "created_at.asc",
            "limit": str(limit),
        },
    )
    if not isinstance(events, list) or not events:
        return {"events": [], "count": 0}

    event_ids = [str(row["id"]) for row in events if row.get("id")]
    store_ids = sorted({str(row["store_id"]) for row in events if row.get("store_id")})
    items = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_items",
        params={
            "select": "event_id,product_name_snapshot,category_snapshot,quantity,unit,unit_price,line_total",
            "event_id": "in.(" + ",".join(event_ids) + ")",
            "order": "created_at.asc",
        },
    ) if event_ids else []
    stores = await _admin_request(
        "GET", "/rest/v1/justpay_stores",
        params={"select": "id,name,city,state", "id": "in.(" + ",".join(store_ids) + ")"},
    ) if store_ids else []
    store_map = {str(row["id"]): row for row in stores if isinstance(row, dict) and row.get("id")}
    item_map: dict[str, list[dict]] = {}
    for item in items if isinstance(items, list) else []:
        item_map.setdefault(str(item.get("event_id")), []).append({
            "product_name": item.get("product_name_snapshot"),
            "category": item.get("category_snapshot"),
            "quantity": item.get("quantity"),
            "unit": item.get("unit"),
            "unit_price": item.get("unit_price"),
            "line_total": item.get("line_total"),
        })
    result = []
    for event in events:
        store = store_map.get(str(event.get("store_id")), {})
        result.append({
            "event_id": event.get("id"),
            "occurred_at": event.get("occurred_at"),
            "source": event.get("source"),
            "total_amount": event.get("total_amount"),
            "validation_status": event.get("validation_status"),
            "store": {
                "name": store.get("name") or "Supermercado não identificado",
                "city": store.get("city") or "",
                "state": store.get("state") or "",
            },
            "items": item_map.get(str(event.get("id")), []),
        })
    return {"events": result, "count": len(result), "limit": limit}


@app.patch("/api/manager/purchases/{event_id}/review")
async def manager_review_purchase(event_id: str, payload: PurchaseReviewRequest, authorization: str | None = Header(default=None)):
    actor_id = await _verify_manager_owner(authorization)
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", event_id):
        raise HTTPException(status_code=422, detail="Identificador de compra inválido.")
    rows = await _admin_request(
        "GET", "/rest/v1/justpay_purchase_events",
        params={"select": "id,validation_status", "id": f"eq.{event_id}", "limit": "1"},
    )
    if not rows:
        raise HTTPException(status_code=404, detail="Registro de compra não encontrado.")
    await _admin_request(
        "PATCH", "/rest/v1/justpay_purchase_events",
        params={"id": f"eq.{event_id}"},
        body={"validation_status": payload.validation_status},
    )
    await _write_manager_audit(actor_id, "purchase_" + payload.validation_status, event_id,
                               (payload.review_note.strip() or "Revisão administrativa do registro de compra.")[:500],
                               module="Revisão de compras")
    return {"status": "updated", "event_id": event_id, "validation_status": payload.validation_status}


from commercial_comparisons import router as commercial_comparisons_router
app.include_router(commercial_comparisons_router)

from commercial_indicators import router as commercial_indicators_router
app.include_router(commercial_indicators_router)



from shopper_insights_reports import router as shopper_insights_reports_router
app.include_router(shopper_insights_reports_router)
