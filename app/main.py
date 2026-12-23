from fastapi import FastAPI

from app.modules.shipments.router import router as shipments_router
from app.modules.system.router import router as system_router

API_V1_PREFIX = "/api/v1"

app = FastAPI(
    title="Freight Marketplace API",
    version="0.1.0",
)

# Служебные эндпоинты (/system/health) не версионируем: их читают мониторинг и Docker.
app.include_router(system_router)
# Бизнес-API живёт под версией: /api/v1/shipments, ...
app.include_router(shipments_router, prefix=API_V1_PREFIX)
