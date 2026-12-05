from fastapi import FastAPI

from .config import settings
from .internal_auth import InternalApiKeyMiddleware

app = FastAPI(title="quantx-ai-server", version="0.1.0")
app.add_middleware(InternalApiKeyMiddleware, api_key=settings.ai_server_api_key)


@app.get("/ai/health")
def health() -> dict:
    return {"status": "healthy"}
