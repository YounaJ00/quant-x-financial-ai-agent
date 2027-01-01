import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.db import init_db
from app.routers import accounts, health, orders

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    yield


# 가상 원장이지만 AI 서버와 다른 프로세스로 띄운다. 같은 프로세스에서 함수로 부르면
# 키 분리와 네트워크 경계가 실제로 생기지 않는다.
app = FastAPI(title="quantx-mock-core-service", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
app.include_router(accounts.router)
app.include_router(orders.router)
