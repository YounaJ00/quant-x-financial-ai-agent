import logging

from fastapi import FastAPI

from .config import settings
from .internal_auth import InternalApiKeyMiddleware
from .routers import kill_switch
from .tools.kill_switch import KillSwitch

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="quantx-ai-server", version="0.1.0")
app.add_middleware(InternalApiKeyMiddleware, api_key=settings.ai_server_api_key)

app.state.kill_switch = KillSwitch(is_active=settings.kill_switch_enabled)

app.include_router(kill_switch.router)


@app.get("/ai/health")
def health() -> dict:
    return {"status": "healthy"}
