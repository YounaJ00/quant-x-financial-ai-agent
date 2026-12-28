import logging

from fastapi import FastAPI

from .config import settings
from .internal_auth import InternalApiKeyMiddleware
from .routers import guardrails, kill_switch, tools
from .tools.kill_switch import KillSwitch
from .tools.registry import create_tool_gateway

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="quantx-ai-server", version="0.1.0")
app.add_middleware(InternalApiKeyMiddleware, api_key=settings.ai_server_api_key)

app.state.kill_switch = KillSwitch(is_active=settings.kill_switch_enabled)
app.state.tool_gateway = create_tool_gateway(app.state.kill_switch)

app.include_router(tools.router)
app.include_router(kill_switch.router)
app.include_router(guardrails.router)


@app.get("/ai/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}
