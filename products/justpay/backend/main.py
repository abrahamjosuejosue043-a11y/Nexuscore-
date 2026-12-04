from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import os

from ai_gateway import assistant_reply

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
    allow_methods=["GET", "POST"],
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
