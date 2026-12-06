import secrets

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response
from starlette.types import ASGIApp

INTERNAL_KEY_HEADER = "X-Internal-API-Key"
PUBLIC_PATHS = {"/ai/health", "/docs", "/openapi.json"}


class InternalApiKeyMiddleware(BaseHTTPMiddleware):
    """AI 서버는 Spring Boot만 호출한다.

    라우팅보다 먼저 검사해, 키가 없으면 어떤 경로가 있는지도 드러나지 않게 한다.
    """

    def __init__(self, app: ASGIApp, api_key: str) -> None:
        super().__init__(app)
        self._api_key = api_key

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)

        provided_key = request.headers.get(INTERNAL_KEY_HEADER, "")
        if not secrets.compare_digest(provided_key.encode(), self._api_key.encode()):
            return JSONResponse(status_code=401, content={"detail": "Invalid internal API key"})
        return await call_next(request)
