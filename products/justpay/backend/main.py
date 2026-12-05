from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
import os
import re

from ai_gateway import assistant_reply, _verify_manager_owner

app = FastAPI(
    title="JustPay AI API",
    version="0.1.0",
    description="Private AI gateway for JustPay consumer and Manager applications.",
)

origins = [v.strip() for v in os.getenv("CORS_ORIGINS", "").split(",") if v.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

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

@app.get("/api/manager/metrics")
async def manager_metrics(authorization: str | None = Header(default=None)):
    """Owner-only read access to aggregate Manager KPI snapshots."""
    from ai_gateway import manager_metrics_reply
    return await manager_metrics_reply(authorization=authorization)

@app.post("/api/manager/copilot")
async def manager_copilot(payload: ManagerCopilotRequest, authorization: str | None = Header(default=None)):
    """Private administrative copilot; backend verifies owner membership."""
    from ai_gateway import manager_copilot_reply
    return await manager_copilot_reply(message=payload.message, authorization=authorization)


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


async def _write_manager_audit(actor_id: str, action: str, record_id: str | None, summary: str):
    await _admin_request(
        "POST",
        "/rest/v1/manager_audit_logs",
        body={"actor_id": actor_id, "action": action, "module": "Equipe e permissões", "record_id": record_id, "summary": summary},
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
